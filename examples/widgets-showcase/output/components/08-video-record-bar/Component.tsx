import React from "react";
import "./styles.css";
import userAvatar from "./assets/user-avatar.png";

/** nondy · Video Record Bar (234×56) */
export default function VideoRecordBar() {
  return (
    <div className="nd-08-video-record-bar">
      <div className="nd-08-video-record-bar__surface" />
      <img className="nd-08-video-record-bar__avatar" src={userAvatar} width="34" height="34" alt="" />
      <svg className="nd-08-video-record-bar__svg" viewBox="0 0 234 56" width="234" height="56" fill="none">
      <circle cx="116.5" cy="27" r="20.2" stroke="#2D2D2D" strokeWidth="1.4"/>
      <circle cx="116.5" cy="27" r="17.8" fill="#FCFCFC"/>
      <circle cx="116.5" cy="27" r="6.6" fill="#D8332F"/>
      <circle cx="197.2" cy="27" r="17" fill="#3A3A3A"/>
      <path d="M193.4 25.5C193.8 23.3 195.7 21.8 198.0 22.1C199.6 22.3 200.8 23.5 201.2 25" stroke="#EAEAEA" strokeWidth="1.35" strokeLinecap="round"/>
      <polyline points="196.0,20.8 197.8,22.1 196.3,23.6" stroke="#EAEAEA" strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M201.0 28.5C200.6 30.7 198.7 32.2 196.4 31.9C194.8 31.7 193.6 30.5 193.2 29" stroke="#EAEAEA" strokeWidth="1.35" strokeLinecap="round"/>
      <polyline points="198.4,33.2 196.6,31.9 198.1,30.4" stroke="#EAEAEA" strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
    </div>
  );
}
