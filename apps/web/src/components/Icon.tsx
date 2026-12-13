import React from 'react';

export type IconName =
  | 'plan'
  | 'practice'
  | 'errors'
  | 'material'
  | 'sun'
  | 'moon'
  | 'back'
  | 'close'
  | 'pattern'
  | 'check'
  | 'file';

interface IconProps {
  name: IconName;
  className?: string;
}

const ICON_PATHS: Record<IconName, React.ReactNode> = {
  plan: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M7 3v4M17 3v4M3 10h18" />
    </>
  ),
  practice: (
    <path d="M5 4h14a1 1 0 0 1 1 1v15H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z M7 4v16M11 9h5m-5 4h5" />
  ),
  errors: (
    <>
      <path d="M5 4h14a1 1 0 0 1 1 1v15H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z M7 4v16M12 9h4m-4 4h2" />
      <circle cx="16" cy="16" r="1" />
    </>
  ),
  material: <path d="M3 7h7l2 2h9v11H3Z M3 7V5h7l2 2" />,
  sun: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" />
    </>
  ),
  moon: <path d="M20 15.5A9 9 0 0 1 8.5 4 9 9 0 1 0 20 15.5Z" />,
  back: <path d="m14 6-6 6 6 6M8 12h12" />,
  close: <path d="M18 6 6 18M6 6l12 12" />,
  pattern: (
    <>
      <circle cx="6" cy="18" r="2" />
      <circle cx="12" cy="6" r="2" />
      <circle cx="18" cy="18" r="2" />
      <path d="M7.5 16.5 11 8M13 8l3.5 8.5" />
    </>
  ),
  check: <path d="m5 12 4.5 4.5L19 7" />,
  file: <path d="M5 3h9l5 5v13H5Zm9 0v6h5M8 13h8m-8 4h6" />,
};

export function Icon({ name, className = 'ico' }: IconProps) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {ICON_PATHS[name]}
    </svg>
  );
}
