export const PRODUCT_NAME =
  process.env.NEXT_PUBLIC_PRODUCT_NAME ?? "AEGIS";
export const PRODUCT_SUBTITLE = "Cloud Security Intelligence";

export function AegisLogo({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-label="AEGIS Shield Logo"
      className="shrink-0"
    >
      <path
        d="M12 2L4 5.5V11.5C4 16.5 7.4 20.9 12 22C16.6 20.9 20 16.5 20 11.5V5.5L12 2Z"
        stroke="#4C8DFF"
        strokeWidth="1.75"
        strokeLinejoin="round"
      />
      <path
        d="M12 6.5L7.5 8.5V11.8C7.5 14.7 9.4 17.3 12 18.2C14.6 17.3 16.5 14.7 16.5 11.8V8.5L12 6.5Z"
        fill="#4C8DFF"
        fillOpacity="0.2"
        stroke="#4C8DFF"
        strokeWidth="1.25"
        strokeLinejoin="round"
      />
    </svg>
  );
}
