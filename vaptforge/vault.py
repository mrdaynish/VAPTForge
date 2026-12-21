"""Single-user encrypted snapshot. No plaintext staging files."""

import json, os, tempfile, secrets, time, hashlib
from pathlib import Path
from contextlib import contextmanager


@contextmanager
def write_guard(path):
    # Lock a stable sibling while checking revision and replacing the file.
    with path.with_suffix(".vf4.lock").open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ValueError("Another process is saving. Retry shortly.") from None
        yield


from Crypto.Cipher import AES
from .assessment import require, migrate, digest

MAGIC = b"VF4\x01"
MAX = 64000000


def check_new(password):
    require(
        isinstance(password, str)
        and 8 <= len(password) <= 256
        and any(c.isupper() for c in password)
        and any(c.islower() for c in password)
        and any(c.isdecimal() for c in password)
        and any(
            c.isprintable() and not c.isspace() and not c.isalnum() for c in password
        ),
        "Use 8–256 characters with uppercase, lowercase, a number and a symbol.",
    )


def derive(password, salt):
    require(
        isinstance(password, str) and 8 <= len(password) <= 256,
        "Use a passphrase of 8 to 256 characters.",
    )
    return hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=67108864, dklen=32
    )


def seal(data, key, salt):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    require(
        len(raw) < MAX,
        "Vault limit reached (64 MB). Remove large images or archive a backup separately.",
    )
    nonce = os.urandom(12)
    box = AES.new(key, AES.MODE_GCM, nonce=nonce)
    body, tag = box.encrypt_and_digest(raw)
    return MAGIC + salt + nonce + tag + body


def unseal(blob, password):
    require(blob[:4] == MAGIC and 48 < len(blob) <= MAX + 48, "Invalid v4 backup.")
    salt = blob[4:20]
    return decrypt(blob, derive(password, salt))


def decrypt(blob, key):
    require(blob[:4] == MAGIC and 48 < len(blob) <= MAX + 48, "Invalid vault.")
    salt = blob[4:20]
    try:
        raw = AES.new(key, AES.MODE_GCM, nonce=blob[20:32]).decrypt_and_verify(
            blob[48:], blob[32:48]
        )
        data = json.loads(raw)
        require(
            data["schema"] == 4 and isinstance(data["projects"], dict),
            "Unsupported vault.",
        )
    except (KeyError, ValueError, TypeError):
        raise ValueError("Incorrect passphrase or damaged backup.")
    return data, key, salt


class Vault:
    def __init__(self, path):
        self.path = Path(path)
        self.lock()

    def lock(self):
        self.data = self.key = self.salt = self.token = None
        self.expiry = 0

    def expire(self):
        if self.data and time.monotonic() >= self.expiry:
            self.lock()

    def touch(self):
        self.expiry = time.monotonic() + 60 * self.data["minutes"]

    def open(self, password, new=False, legacy=None, backup=None):
        require(new != self.path.exists(), "Vault changed. Reload the page.")
        if new and backup is None:
            check_new(password)
            data = dict(
                schema=4,
                revision=0,
                minutes=15,
                projects=migrate(legacy) if legacy else {},
            )
            salt = os.urandom(16)
            key = derive(password, salt)
        else:
            blob = backup if backup is not None else self.path.read_bytes()
            data, key, salt = unseal(blob, password)
            if new:
                # A restored copy has its own identity and recovery setup.
                salt = os.urandom(16)
                key = derive(password, salt)
        self.salt = salt
        self.key = key
        if new:
            try:
                self.commit(data, True)
            except Exception:
                self.lock()
                raise
        else:
            self.data = data
            self.hash = digest(blob)
        self.token = secrets.token_urlsafe(32)
        self.touch()

    @property
    def envelope(self):
        return self.path.with_suffix(".vf4.recovery")

    def recovery_enabled(self):
        try:
            with self.envelope.open("rb") as f:
                slot = f.read(81)
            with self.path.open("rb") as f:
                header = f.read(20)
            return len(slot) == 80 and header == slot[:20] and header.startswith(MAGIC)
        except OSError:
            return False

    def verify_current(self, current):
        require(
            self.key is not None
            and secrets.compare_digest(derive(current, self.salt), self.key),
            "Incorrect current passphrase.",
        )
        require(
            digest(self.path.read_bytes()) == self.hash,
            "Vault changed. Lock and reopen.",
        )

    def revoke(self, current):
        with write_guard(self.path):
            self.verify_current(current)
            self.envelope.unlink(missing_ok=True)

    def issue(self, current):
        with write_guard(self.path):
            return self._issue(current)

    def _issue(self, current):
        self.verify_current(current)
        # The separate random recovery secret never goes into the vault or its envelope.
        secret = secrets.token_bytes(32)
        nonce = secrets.token_bytes(12)
        box = AES.new(secret, AES.MODE_GCM, nonce=nonce)
        header = MAGIC + self.salt
        box.update(header)
        wrapped, tag = box.encrypt_and_digest(self.key)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
            temp = Path(f.name)
        try:
            with temp.open("wb") as f:
                f.write(header + nonce + tag + wrapped)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp, self.envelope)
        finally:
            temp.unlink(missing_ok=True)
        raw = secret.hex().upper()
        return "-".join(raw[i : i + 8] for i in range(0, 64, 8))

    def replace_secret(self, password, *, recovery=None, current=None):
        check_new(password)
        blob = self.path.read_bytes()
        if recovery is not None:
            message = "Invalid recovery key or recovery unavailable for this vault."
            require(
                isinstance(recovery, str)
                and len(recovery) <= 160
                and self.recovery_enabled(),
                message,
            )
            with self.envelope.open("rb") as f:
                slot = f.read(81)
            try:
                secret = bytes.fromhex(recovery.replace("-", ""))
                require(len(secret) == 32 and slot[:20] == blob[:20], message)
                box = AES.new(secret, AES.MODE_GCM, nonce=slot[20:32])
                box.update(slot[:20])
                key = box.decrypt_and_verify(slot[48:], slot[32:48])
            except ValueError:
                raise ValueError(message) from None
        else:
            self.verify_current(current)
            key = self.key
        data, _, salt = decrypt(blob, key)
        require(
            not secrets.compare_digest(derive(password, salt), key),
            "Choose a different passphrase.",
        )
        # Re-encrypt with a new salt. Old envelopes cannot open this version.
        fresh = Vault(self.path)
        fresh.hash = digest(blob)
        fresh.salt = os.urandom(16)
        fresh.key = derive(password, fresh.salt)
        with write_guard(self.path):
            if recovery is not None:
                require(
                    self.recovery_enabled()
                    and secrets.compare_digest(self.envelope.read_bytes(), slot),
                    message,
                )
            fresh._commit(data)
            self.lock()
            try:
                self.envelope.unlink(missing_ok=True)
            except OSError:
                pass  # A leftover wrapped key is bound to the previous salt.

    def commit(self, data, new=False):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with write_guard(self.path):
            self._commit(data, new)

    def _commit(self, data, new=False):
        data = {**data, "revision": data["revision"] + 1}
        blob = seal(data, self.key, self.salt)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        try:
            if new:
                os.link(tmp, self.path)
            else:
                require(
                    digest(self.path.read_bytes()) == self.hash,
                    "Vault changed elsewhere. Lock and reopen.",
                )
                os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)
        self.data = data
        self.hash = digest(blob)
