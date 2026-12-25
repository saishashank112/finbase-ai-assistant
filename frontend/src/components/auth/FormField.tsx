import React from "react";

interface FormFieldProps {
  id: string;
  label: string;
  error?: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}

export function FormField({ id, label, error, icon, children }: FormFieldProps) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-semibold text-[#0B1D3A]">
        {label}
      </label>
      <div className="relative flex items-center">
        {icon && (
          <span className="pointer-events-none absolute left-3.5 text-slate-400">{icon}</span>
        )}
        {children}
      </div>
      {error && (
        <p role="alert" className="text-xs font-medium text-rose-600">
          {error}
        </p>
      )}
    </div>
  );
}
