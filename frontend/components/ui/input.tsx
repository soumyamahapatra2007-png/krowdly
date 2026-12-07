export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  type?: "text" | "search" | "number";
  placeholder?: string;
}

export const Input = ({
  type = "text",
  placeholder,
  className,
  ...props
}: InputProps) => (
  <input
    type={type}
    placeholder={placeholder}
    className={`rounded-md border input-bordered focus-outline outline-none transition-colors ${className}`}
    {...props}
  />
);
