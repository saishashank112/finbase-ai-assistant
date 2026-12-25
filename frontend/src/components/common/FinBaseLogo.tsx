interface FinBaseLogoProps {
  subtitle?: string;
  size?: "sm" | "md" | "lg";
}

export function FinBaseLogo({ subtitle, size = "md" }: FinBaseLogoProps) {
  const iconSize = size === "lg" ? 36 : size === "sm" ? 26 : 30;
  const textClass =
    size === "lg" ? "text-2xl" : size === "sm" ? "text-lg" : "text-[22px]";

  return (
    <span className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={iconSize}
        height={iconSize}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <path
          d="M7 10.5C7 6.91015 9.91015 4 13.5 4H33C34.6569 4 36 5.34315 36 7C36 9.76142 33.7614 12 31 12H15.5C14.1193 12 13 13.1193 13 14.5V16.5H27C28.6569 16.5 30 17.8431 30 19.5C30 22.2614 27.7614 24.5 25 24.5H13V33C13 34.6569 11.6569 36 10 36C8.34315 36 7 34.6569 7 33V10.5Z"
          fill="url(#finbase-mark-grad)"
        />
        <defs>
          <linearGradient
            id="finbase-mark-grad"
            x1="7"
            y1="4"
            x2="34"
            y2="34"
            gradientUnits="userSpaceOnUse"
          >
            <stop stopColor="#2563EB" />
            <stop offset="1" stopColor="#0B47B8" />
          </linearGradient>
        </defs>
      </svg>
      <span className={`${textClass} font-bold tracking-tight text-[#0B1D3A] leading-none`}>
        FinBase
      </span>
      {subtitle && (
        <>
          <span className="h-5 w-px bg-slate-200" aria-hidden="true" />
          <span className="text-sm font-medium text-slate-600 whitespace-nowrap">{subtitle}</span>
        </>
      )}
    </span>
  );
}
