# Code signing policy

## Status and scope

V5 RC1 is unsigned. The proposed arrangement, subject to acceptance, is “Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org)”. A signed release will identify its publisher and include fresh SHA-256 checksums. Signing verifies origin and integrity. Windows may still warn about new files.

## Responsibilities

[Mrdaynish](https://github.com/mrdaynish) maintains the source, reviews contributions and is the designated signing approver. Before enabling signing, require MFA for everyone with repository or signing access. Review external changes, dependencies and build scripts. Approve each request manually after matching the GitHub run and reviewed main commit. Sign only the VAPTForge launcher and installer. Third-party runtimes retain their own signatures.

## Privacy

VAPTForge uses a local browser interface and stores workspace data on the computer. It does not send reports to SignPath. Users control where exports are saved and shared. Links to external websites are subject to the destination’s privacy policy. The build process submits the project's compiled files and build metadata for signing. Never include a real vault, client data or private keys in a build.

## Maintainer setup after approval

1. Connect the [SignPath GitHub integration](https://docs.signpath.io/trusted-build-systems/github) to this repository. Restrict the signing policy to reviewed main builds from the Windows signing workflow and require manual approval.
2. Create two ZIP artifact configurations. The launcher configuration named `launcher` must accept only VAPTForge.exe. The `installer` configuration must accept only VAPTForge-Setup-x64.exe. Require VAPTForge product metadata and the reviewed version on both.
3. In GitHub Actions settings, store a submitter-only token as the secret `SIGNPATH_API_TOKEN`. Set variables `SIGNPATH_ORGANIZATION_ID`, `SIGNPATH_PROJECT_SLUG`, `SIGNPATH_POLICY_SLUG` and `SIGNPATH_CERT_SHA256`. Obtain the 64 hexadecimal digit certificate fingerprint independently from the approved provider. Review certificate rotations before updating it.
4. Run **Windows signing** on main. Leave signing unchecked for a rehearsal. For a production run, check the box and approve the launcher first, then the installer. The workflow verifies each timestamped signature and pinned certificate, packages the signed launcher and recalculates both hashes.
5. Review the signed-windows-x64 artifact and test on a clean Windows machine. Publish separately under a new release tag with the code signing policy linked. The regular release workflow remains separate and must not be used to claim a signed build.
