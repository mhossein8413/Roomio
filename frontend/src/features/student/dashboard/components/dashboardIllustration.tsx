export default function DashboardIllustration() {
  return (
    <svg viewBox="0 0 430 270" role="img" aria-label="تصویرسازی ساختمان خوابگاه" className="h-auto w-full max-w-[430px]">
      <defs>
        <linearGradient id="dorm-building" x1="0" y1="0" x2="1" y2="1">
          <stop stopColor="#e1f8ed" /><stop offset="1" stopColor="#76c6b6" />
        </linearGradient>
      </defs>
      <ellipse cx="215" cy="245" rx="180" ry="13" fill="#082f2b" opacity=".25" />
      <path d="M48 220h332l-31 20H78z" fill="#0b3d37" />
      <path d="M75 70 120 42h145l42 28v150H75z" fill="url(#dorm-building)" stroke="#d6f8ee" strokeWidth="3"/>
      <path d="M75 70h232v150H75z" fill="#277c70" opacity=".22"/>
      {[92,137,182,227].map((x) => [88,132,176].map((y) =>
        <g key={`${x}-${y}`}><rect x={x} y={y} width="30" height="29" rx="3" fill="#205e56" stroke="#dcf8ef" strokeWidth="2"/><path d={`M${x+15} ${y+1}v27m-14-13h28`} stroke="#76c6b6"/></g>
      ))}
      <path d="M160 220v-47h42v47" fill="#245e55" stroke="#e1f8ed" strokeWidth="3"/>
      <path d="M150 220h62" stroke="#e1f8ed" strokeWidth="4"/>
      <path d="M330 215v-28m0 10c-29-9-22-30-1-15 17-23 31-7 1 15m25 18v-18m0 8c-17-5-14-15 0-9 12-12 20-1 0 9" fill="#8fceac" stroke="#b9f0d2" strokeWidth="2"/>
      <circle cx="350" cy="58" r="25" fill="#f4d7a6" opacity=".9"/><path d="M350 20v-8m0 92v-8m38-38h8m-92 0h8m65-27 6-6m-65 65 6-6" stroke="#f4d7a6" strokeWidth="3" strokeLinecap="round"/>
    </svg>
  );
}
