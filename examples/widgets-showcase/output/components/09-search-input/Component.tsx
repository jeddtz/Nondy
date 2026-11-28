import React from "react";
import "./styles.css";

/** nondy · Search Input (202×53) */
export default function SearchInput() {
  return (
    <div className="nd-09-search-input">
      <div className="nd-09-search-input__surface" />
      <span className="nd-09-search-input__placeholder">Search</span>
      <svg className="nd-09-search-input__icon" viewBox="0 0 16 16" width="16" height="16" fill="none">
      <circle cx="7.4" cy="7.4" r="5.7" stroke="#484848" strokeWidth="1.35"/>
      <line x1="11.6" y1="11.6" x2="14.3" y2="14.3" stroke="#484848" strokeWidth="1.4" strokeLinecap="round"/>
    </svg>
    </div>
  );
}
