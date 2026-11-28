import React from "react";
import "./styles.css";

/** nondy · Analog Clock (235×235) */
export default function AnalogClock() {
  return (
    <div className="nd-02-analog-clock">
      <svg className="nd-02-analog-clock__dial" viewBox="0 0 235 235" width="235" height="235">
      <defs>
        <filter id="handShadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="2.2" stdDeviation="2" floodColor="#00124D" floodOpacity="0.5"/>
        </filter>
      </defs>
      <circle cx="116.75" cy="117.1" r="114.15" fill="#EBF0FC" stroke="#767BA8" strokeWidth="1.1"/>
      <circle cx="116.75" cy="117.1" r="108.4" fill="#0247D3" stroke="#1144A0" strokeWidth="0.9"/>
      <line x1="116.75" y1="23.1" x2="116.75" y2="13.3" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="164.65" y1="34.13" x2="168.65" y2="27.21" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="199.72" y1="69.2" x2="206.64" y2="65.2" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="210.75" y1="117.1" x2="220.55" y2="117.1" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="199.72" y1="165.0" x2="206.64" y2="169.0" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="164.65" y1="200.07" x2="168.65" y2="206.99" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="116.75" y1="211.1" x2="116.75" y2="220.9" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="68.85" y1="200.07" x2="64.85" y2="206.99" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="33.78" y1="165.0" x2="26.86" y2="169.0" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="22.75" y1="117.1" x2="12.95" y2="117.1" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="33.78" y1="69.2" x2="26.86" y2="65.2" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/><line x1="68.85" y1="34.13" x2="64.85" y2="27.21" stroke="#B8D6FF" strokeWidth="1.35" strokeLinecap="round"/>
      <text x="117.2" y="30.5" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">12</text><text x="162.2" y="43.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">1</text><text x="191.2" y="71.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">2</text><text x="204.2" y="117.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">3</text><text x="192.0" y="165.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">4</text><text x="164.2" y="190.5" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">5</text><text x="116.8" y="203.2" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">6</text><text x="76.2" y="190.5" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">7</text><text x="43.5" y="164.5" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">8</text><text x="29.8" y="117.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">9</text><text x="43.0" y="70.5" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">10</text><text x="72.0" y="43.0" fill="#EEF5FF" fontSize="12.8" fontWeight="600" textAnchor="middle" dominantBaseline="central">11</text>
      <g filter="url(#handShadow)">
        <line x1="116.75" y1="117.1" x2="167.0" y2="86.0" stroke="#1C348B" strokeWidth="5.0" strokeLinecap="round"/>
        <line x1="116.75" y1="117.1" x2="120.4" y2="204.5" stroke="#1C348B" strokeWidth="5.0" strokeLinecap="round"/>
        <line x1="125.5" y1="116.6" x2="16.0" y2="126.2" stroke="#CF9696" strokeWidth="1.45" strokeLinecap="round"/>
      </g>
      <circle cx="116.75" cy="117.1" r="4.8" fill="#DF7B63"/>
      <circle cx="116.75" cy="117.1" r="2.1" fill="#FFF7F0"/>
    </svg>
    </div>
  );
}
