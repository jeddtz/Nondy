import React from "react";
import "./styles.css";
import bgClean from "./assets/bg-clean.png";

/** nondy · Profile Card (208×299) */
export default function ProfileCard() {
  return (
    <div className="nd-04-profile-card">
      <img className="nd-04-profile-card__bg" src={bgClean} width="208" height="299" alt="" />
      <p className="nd-04-profile-card__name">Seo-yeon</p>
      <p className="nd-04-profile-card__bio">논리와 감성의 경계에서 사용자 여정을 시각적 경험<br />으로 바꿉니다</p>
      <span className="nd-04-profile-card__lbl" style={{ left: 18 }}>Liked</span>
      <span className="nd-04-profile-card__val" style={{ left: 31 }}>10.2M</span>
      <span className="nd-04-profile-card__lbl" style={{ left: 90 }}>Followers</span>
      <span className="nd-04-profile-card__val" style={{ left: 105 }}>2.8M</span>
      <span className="nd-04-profile-card__lbl" style={{ left: 156 }}>Projects</span>
      <span className="nd-04-profile-card__val" style={{ left: 170 }}>250</span>
      <svg className="nd-04-profile-card__svg" viewBox="0 0 208 299" width="208" height="299" fill="none">
      <path d="M93.5 154.2L95.6 155.7L98.1 155.4L99.1 157.7L101.4 158.9L100.9 161.4L102.2 163.6L100.4 165.4L100.4 167.9L98 168.6L96.6 170.7L94.2 169.9L91.8 170.7L90.4 168.6L88 167.9L88 165.4L86.2 163.6L87.5 161.4L87 158.9L89.3 157.7L90.3 155.4L92.8 155.7Z" fill="#FFFFFF"/>
      <path d="M91.2 162.5L92.8 164.1L96.0 160.8" stroke="#28489C" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M23.2 227.5C23.2 227.5 18.2 224.4 18.2 221.0C18.2 219.2 19.6 218.0 21.1 218.0C22.1 218.0 22.8 218.5 23.2 219.2C23.6 218.5 24.3 218.0 25.3 218.0C26.8 218.0 28.2 219.2 28.2 221.0C28.2 224.4 23.2 227.5 23.2 227.5Z" fill="#FFFFFF"/>
      <circle cx="94.2" cy="219.9" r="2.3" fill="#FFFFFF"/>
      <path d="M90.3 227.1C90.3 224.8 92.0 223.4 94.2 223.4C96.4 223.4 98.1 224.8 98.1 227.1Z" fill="#FFFFFF"/>
      <circle cx="98.3" cy="220.8" r="1.7" fill="#DCE5F7"/>
      <path d="M97.4 226.8C97.6 225.1 98.7 224.1 100.3 224.1C101.2 224.1 102 224.8 102.2 226.8Z" fill="#DCE5F7"/>
      <polygon points="161,217.8 166,220.5 161,223.1 156,220.5" fill="#FFFFFF"/>
      <polyline points="156,222.8 161,225.4 166,222.8" stroke="#FFFFFF" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round"/>
      <polyline points="156,225.1 161,227.7 166,225.1" stroke="#FFFFFF" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round"/>
    </svg>
      <button className="nd-04-profile-card__btn" type="button">Send Inquiry</button>
    </div>
  );
}
