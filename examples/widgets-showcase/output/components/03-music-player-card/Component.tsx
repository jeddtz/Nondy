import React from "react";
import "./styles.css";
import artistBadge from "./assets/artist-badge.png";

/** nondy · Music Player Card (156×147) */
export default function MusicPlayerCard() {
  return (
    <div className="nd-03-music-player-card">
      <div className="nd-03-music-player-card__surface" />
      <img className="nd-03-music-player-card__art" src={artistBadge} width="49" height="49" alt="" />
      <p className="nd-03-music-player-card__title">God is a Weapon</p>
      <p className="nd-03-music-player-card__artist">Falling in Reverse</p>
      <svg className="nd-03-music-player-card__icons" viewBox="0 0 156 147" width="156" height="147" fill="none">
      <path d="M130 31.5H132.8C134.2 31.5 135 32.5 136 34C137 35.5 137.8 36.5 139.2 36.5H141" stroke="#E2E2E2" strokeWidth="1.25" strokeLinecap="round"/>
      <path d="M130 36.5H132.8C134.2 36.5 135 35.5 136 34C137 32.5 137.8 31.5 139.2 31.5H141" stroke="#E2E2E2" strokeWidth="1.25" strokeLinecap="round"/>
      <path d="M139.3 29.8L141.2 31.5L139.3 33.2" stroke="#E2E2E2" strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M139.3 34.8L141.2 36.5L139.3 38.2" stroke="#E2E2E2" strokeWidth="1.25" strokeLinecap="round" strokeLinejoin="round"/>
      <line x1="34.8" y1="115.5" x2="34.8" y2="128.5" stroke="#D5D5D5" strokeWidth="1.3" strokeLinecap="round"/>
      <polygon points="36.5,122 44.5,116.5 44.5,127.5" stroke="#D5D5D5" strokeWidth="1.25" strokeLinejoin="round"/>
      <circle cx="76" cy="121.5" r="8.3" stroke="#DCDCDC" strokeWidth="1.25"/>
      <polygon points="74.3,118.6 79.1,121.5 74.3,124.4" stroke="#DCDCDC" strokeWidth="1.2" strokeLinejoin="round"/>
      <polygon points="115.5,122 107.5,116.5 107.5,127.5" stroke="#D5D5D5" strokeWidth="1.25" strokeLinejoin="round"/>
      <line x1="117.2" y1="115.5" x2="117.2" y2="128.5" stroke="#D5D5D5" strokeWidth="1.3" strokeLinecap="round"/>
    </svg>
    </div>
  );
}
