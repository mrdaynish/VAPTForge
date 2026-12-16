import React, { createContext, useContext, useId, useState } from "react";
import { CircleAlert } from "lucide-react";

const Errors = createContext({});
const missing = {
  name: "Enter a workspace name.",
  scope: "Describe the systems and permissions in scope.",
  title: "Give this observation a short title.",
  asset: "Name the affected system or application.",
  evidence: "Describe what you observed.",
  note: "Add evidence for your review decision.",
};
function check(field) {
  if (field.type === "file") {
    const file = field.files[0];
    if (!file)
      return field.accept === ".json"
        ? "Choose a JSON catalog."
        : "Choose a report to import.";
    if (!file.size) return "This file is empty. Choose a file with data.";
    if (file.size > 5000000) return "Choose a file no larger than 5 MB.";
    if (
      !field.accept
        .split(",")
        .some((ext) => file.name.toLowerCase().endsWith(ext))
    )
      return field.accept === ".json"
        ? "Choose a JSON catalog."
        : "Choose a CSV, HTML, JSON, XML or Nessus file.";
  }
  if (field.getAttribute("aria-required") === "true" && !field.value.trim())
    return missing[field.name] || "Enter a value.";
  if (field.type === "date" && !field.validity.valid)
    return "Enter a complete calendar date.";
  if (!field.validity.valid) return "Check the value in this field.";
}
export function Form({ children, onSubmit }) {
  const [errors, setErrors] = useState({});
  function submit(event) {
    event.preventDefault();
    const fields = Array.from(event.currentTarget.elements).filter(
      (el) => el.name,
    );
    const next = {};
    for (const field of fields) {
      const issue = check(field);
      if (issue) next[field.name] = issue;
    }
    setErrors(next);
    const first = fields.find((el) => next[el.name]);
    if (!first) return onSubmit(event);
    requestAnimationFrame(() => {
      first.focus({ preventScroll: true });
      first.scrollIntoView({ block: "nearest" });
    });
  }
  function update({ target }) {
    if (errors[target.name])
      setErrors({ ...errors, [target.name]: check(target) });
  }
  return (
    <Errors.Provider value={errors}>
      <form noValidate onSubmit={submit} onChange={update}>
        {children}
      </form>
    </Errors.Provider>
  );
}
export function Field({ as: Control = "input", required, ...props }) {
  const id = useId(),
    error = useContext(Errors)[props.name];
  return (
    <>
      <Control
        {...props}
        aria-required={required || undefined}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? id : undefined}
      />
      {error && (
        <span id={id} className="fieldError" aria-live="polite">
          <CircleAlert aria-hidden="true" />
          {error}
        </span>
      )}
    </>
  );
}
