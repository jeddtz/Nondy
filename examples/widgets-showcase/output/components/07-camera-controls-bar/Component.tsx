import React from "react";
import "./styles.css";

/** nondy · Camera Controls Bar (230×42) */
export default function CameraControlsBar() {
  return (
    <div className="nd-07-camera-controls-bar">
      <div className="nd-07-camera-controls-bar__surface" />
      <span className="nd-07-camera-controls-bar__hdr">HDR</span>
      <svg className="nd-07-camera-controls-bar__svg" viewBox="0 0 230 42" width="230" height="42" fill="none">
      <path d="M15.5 17V15.2C15.5 14 16.5 13 17.7 13H19.5" stroke="#EAEAEA" strokeWidth="1.4" strokeLinecap="round"/>
      <path d="M23.5 13H25.3C26.5 13 27.5 14 27.5 15.2V17" stroke="#EAEAEA" strokeWidth="1.4" strokeLinecap="round"/>
      <path d="M15.5 21V22.8C15.5 24 16.5 25 17.7 25H19.5" stroke="#EAEAEA" strokeWidth="1.4" strokeLinecap="round"/>
      <circle cx="21.2" cy="19.2" r="2.2" fill="#F2F2F2"/>
      <circle cx="25.8" cy="23.8" r="1.4" fill="#EAEAEA"/>
      <polygon points="46.2,13 41.2,19.8 44.6,19.8 43.4,25 48.8,18 45.4,18" fill="#FAFAFA"/>
      <circle cx="140.5" cy="19.0" r="6.0" stroke="#6E6E6E" strokeWidth="1.0" strokeDasharray="1.6 1.6"/>
      <circle cx="140.5" cy="19.0" r="3.9" stroke="#787878" strokeWidth="1.0"/>
      <circle cx="140.5" cy="19.0" r="1.6" stroke="#787878" strokeWidth="1.0"/>
      <circle cx="200" cy="19.0" r="5.0" stroke="#D8D8D8" strokeWidth="1.35" strokeDasharray="2.4 1.2"/>
      <circle cx="200" cy="19.0" r="2.1" stroke="#D8D8D8" strokeWidth="1.2"/>
      <circle cx="207.2" cy="14.2" r="2.1" fill="#AD4A52"/>
    </svg>
    </div>
  );
}
