interface PinkyAvatarProps {
  className?: string;
}

export default function PinkyAvatar({ className = "h-8 w-8" }: PinkyAvatarProps) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-label="Pinky avatar">
      <defs>
        <radialGradient id="pinky-bg" cx="35%" cy="30%" r="75%">
          <stop offset="0" stopColor="#fff7f2" />
          <stop offset="1" stopColor="#fbe4e4" />
        </radialGradient>
        <linearGradient id="pinky-hair" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#9a6a4a" />
          <stop offset="1" stopColor="#6e4429" />
        </linearGradient>
        <radialGradient id="pinky-skin" cx="40%" cy="35%" r="70%">
          <stop offset="0" stopColor="#ffe8d6" />
          <stop offset="1" stopColor="#ffd9bd" />
        </radialGradient>
      </defs>

      <circle cx="32" cy="32" r="32" fill="url(#pinky-bg)" />

      {/* pigtails, wavy */}
      <path
        d="M13 27c-6 1-9 8-6 14 2 4 7 6 10 3-4-1-6-5-5-9 1-4 4-6 7-6z"
        fill="url(#pinky-hair)"
      />
      <path
        d="M51 27c6 1 9 8 6 14-2 4-7 6-10 3 4-1 6-5 5-9-1-4-4-6-7-6z"
        fill="url(#pinky-hair)"
      />

      {/* shoulders / pink top */}
      <path d="M14 56c2-7 9-12 18-12s16 5 18 12z" fill="#f3a6b8" />
      {/* necklace */}
      <path d="M27 47q5 4 10 0" stroke="#e0b559" strokeWidth="1.2" fill="none" />
      <path d="M32 47.5l1.6 1.6-1.6 1.6-1.6-1.6z" fill="#f0c869" />

      {/* head */}
      <circle cx="32" cy="30" r="16" fill="url(#pinky-skin)" />

      {/* ears */}
      <circle cx="16.5" cy="31" r="2.6" fill="#ffd9bd" />
      <circle cx="47.5" cy="31" r="2.6" fill="#ffd9bd" />

      {/* hair top + side-swept fringe */}
      <path
        d="M15 26C15 14 22 7 32 7s17 7 17 19c-3-4-7-6-10-5 1-3 0-5-2-6-1 3-4 5-7 5s-6-2-7-5c-2 1-3 3-2 6-3-1-7 1-10 5z"
        fill="url(#pinky-hair)"
      />

      {/* eyebrows */}
      <path d="M21 24q3-2 6-0.5" stroke="#6e4429" strokeWidth="1.4" fill="none" strokeLinecap="round" />
      <path d="M37 23.5q3-1.5 6 0.5" stroke="#6e4429" strokeWidth="1.4" fill="none" strokeLinecap="round" />

      {/* big eyes */}
      <ellipse cx="24.5" cy="30" rx="4.2" ry="5.2" fill="#4a2f22" />
      <ellipse cx="39.5" cy="30" rx="4.2" ry="5.2" fill="#4a2f22" />
      <circle cx="23" cy="27.5" r="1.3" fill="#ffffff" />
      <circle cx="38" cy="27.5" r="1.3" fill="#ffffff" />
      <circle cx="26" cy="32" r="0.8" fill="#ffffff" opacity="0.7" />
      <circle cx="41" cy="32" r="0.8" fill="#ffffff" opacity="0.7" />

      {/* rosy cheeks */}
      <ellipse cx="20.5" cy="36" rx="3.4" ry="2.2" fill="#f7a8a0" opacity="0.75" />
      <ellipse cx="43.5" cy="36" rx="3.4" ry="2.2" fill="#f7a8a0" opacity="0.75" />

      {/* nose + smile */}
      <path d="M31.5 33.5q0.8 1.2 0 2" stroke="#e0a37e" strokeWidth="1" fill="none" strokeLinecap="round" />
      <path d="M27 38q5 3.4 10 0" stroke="#c1494f" strokeWidth="1.6" fill="none" strokeLinecap="round" />

      {/* bows */}
      <g transform="translate(11 24) rotate(-12)">
        <path d="M0 0 L-5.5 -3.5 L-5.5 3.5 Z" fill="#ffffff" stroke="#e8d9d9" strokeWidth="0.6" />
        <path d="M0 0 L5.5 -3.5 L5.5 3.5 Z" fill="#ffffff" stroke="#e8d9d9" strokeWidth="0.6" />
        <circle cx="0" cy="0" r="1.8" fill="#f3d4d4" />
      </g>
      <g transform="translate(53 24) rotate(12)">
        <path d="M0 0 L-5.5 -3.5 L-5.5 3.5 Z" fill="#ffffff" stroke="#e8d9d9" strokeWidth="0.6" />
        <path d="M0 0 L5.5 -3.5 L5.5 3.5 Z" fill="#ffffff" stroke="#e8d9d9" strokeWidth="0.6" />
        <circle cx="0" cy="0" r="1.8" fill="#f3d4d4" />
      </g>
    </svg>
  );
}
