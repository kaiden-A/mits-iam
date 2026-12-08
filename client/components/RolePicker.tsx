"use client";

import type { Role } from "@/lib/types";
import { cn } from "@/lib/utils";

export function RolePicker({
  roles,
  value,
  onChange,
  idPrefix = "role",
  disabled = false,
  lockedKeys = [],
}: {
  roles: Role[];
  value: string[];
  onChange: (next: string[]) => void;
  idPrefix?: string;
  disabled?: boolean;
  lockedKeys?: string[];
}) {
  if (roles.length === 0) {
    return <p className="iam-hint">Belum ada jawatan.</p>;
  }

  function toggle(key: string) {
    if (value.includes(key)) {
      onChange(value.filter((item) => item !== key));
    } else {
      onChange([...value, key]);
    }
  }

  return (
    <div className="iam-role-grid">
      {roles.map((role) => {
        const checked = value.includes(role.key);
        const lockedByRole = lockedKeys.includes(role.key);
        const locked = disabled || !role.isGranted || lockedByRole;
        return (
          <label
            key={role.key}
            className={cn(
              "iam-role-option",
              checked && "is-selected",
              locked && "is-disabled",
            )}
          >
            <input
              id={`${idPrefix}-${role.key}`}
              type="checkbox"
              checked={checked}
              disabled={locked}
              onChange={() => toggle(role.key)}
            />
            <span>
              <strong>{role.displayName}</strong>
              <span>
                {role.group || "Jawatan"}
                {lockedByRole
                  ? " · hanya Super Admin"
                  : !role.isGranted
                    ? " · belum tersedia"
                    : ""}
              </span>
            </span>
          </label>
        );
      })}
    </div>
  );
}
