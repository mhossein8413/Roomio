
export function FormField({
  label,
  required,
  children,
}: {
  label: string;
  required?: boolean;
  children: React.ReactNode;
}) {
  return (
    <label className="block min-w-0">
      <span className="mb-2 block text-xs font-semibold text-muted-foreground">
        {label}
        {required && <span className="mr-1 text-red-500">*</span>}
      </span>

      {children}
    </label>
  );
}
