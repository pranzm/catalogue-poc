/**
 * ═══════════════════════════════════════════════════════════════════════
 * WelcomeScreen.tsx — Landing / Onboarding Page
 * ═══════════════════════════════════════════════════════════════════════
 * Full-screen overlay shown when the application first loads.
 * Provides a visual introduction to the application's capabilities:
 *   - PDF to Template conversion
 *   - Excel automation
 *   - Visual editor
 *   - Instant export
 *
 * Uses createPortal to render on top of everything in document.body.
 * Includes animated gradient blobs and a fade-out transition when
 * the user clicks "Launch Studio".
 *
 * Props:
 *   onEnter: () => void — called after the fade-out animation completes
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState } from 'react'
import { createPortal } from 'react-dom'

type Props = {
  onEnter: () => void
}

export default function WelcomeScreen({ onEnter }: Props) {
  const [fading, setFading] = useState(false)

  const handleEnter = () => {
    setFading(true)
    setTimeout(onEnter, 800) // Match CSS transition
  }

  return createPortal(
    <div className={`welcome-overlay ${fading ? 'fade-out' : ''}`}>
      <div className="welcome-bg">
        <div className="blob blob-1"></div>
        <div className="blob blob-2"></div>
        <div className="blob blob-3"></div>
      </div>

      <div className="welcome-content">
        <div className="hero-section">
          <div className="badge">v1.2 Beta</div>
          <h1 className="hero-title">
            Catalogue <span className="gradient-text">Studio</span>
          </h1>
          <p className="hero-subtitle">
            Transform static PDFs and raw Excel data into interactive, editable
            masterpieces. The next generation of catalogue automation.
          </p>

          <button className="enter-btn" onClick={handleEnter}>
            <span>Launch Studio</span>
            <svg /* Icon */ width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </button>
        </div>

        <div className="features-grid">
          <div className="feature-card">
            <div className="icon">📄</div>
            <h3>PDF to Template</h3>
            <p>Upload existing PDFs and instantly make every text and image editable.</p>
          </div>
          <div className="feature-card">
            <div className="icon">📊</div>
            <h3>Excel Automation</h3>
            <p>Convert Master Files into structured multi-page catalogues automatically.</p>
          </div>
          <div className="feature-card">
            <div className="icon">🎨</div>
            <h3>Visual Editor</h3>
            <p>Drag, drop, resize, and style elements with a professional canvas tool.</p>
          </div>
          <div className="feature-card">
            <div className="icon">🚀</div>
            <h3>Instant Export</h3>
            <p>Generate high-fidelity PDFs ready for print or digital distribution.</p>
          </div>
        </div>
      </div>

      <style>{`
        .welcome-overlay {
          position: fixed;
          inset: 0;
          z-index: 9999;
          background: #0f172a;
          color: white;
          display: flex;
          align-items: center;
          justify-content: center;
          font-family: 'Inter', sans-serif;
          transition: opacity 0.8s ease, transform 0.8s ease;
        }
        .welcome-overlay.fade-out {
          opacity: 0;
          transform: scale(1.05);
          pointer-events: none;
        }

        /* Animated Background */
        .welcome-bg {
          position: absolute;
          inset: 0;
          overflow: hidden;
          opacity: 0.4;
        }
        .blob {
          position: absolute;
          border-radius: 50%;
          filter: blur(80px);
          animation: float 20s infinite alternate;
        }
        .blob-1 { width: 500px; height: 500px; bg: #4f46e5; top: -10%; left: -10%; background: #4f46e5; animation-delay: 0s; }
        .blob-2 { width: 400px; height: 400px; bg: #ec4899; bottom: -10%; right: -5%; background: #ec4899; animation-delay: -5s; }
        .blob-3 { width: 300px; height: 300px; bg: #06b6d4; top: 40%; left: 40%; background: #06b6d4; animation-delay: -10s; }

        @keyframes float {
          0% { transform: translate(0, 0) scale(1); }
          100% { transform: translate(30px, 50px) scale(1.1); }
        }

        .welcome-content {
          position: relative;
          max-width: 1000px;
          padding: 40px;
          text-align: center;
          z-index: 10;
        }

        .badge {
          display: inline-block;
          padding: 6px 12px;
          background: rgba(255,255,255,0.1);
          border: 1px solid rgba(255,255,255,0.2);
          border-radius: 20px;
          font-size: 12px;
          letter-spacing: 1px;
          margin-bottom: 24px;
          text-transform: uppercase;
          backdrop-filter: blur(10px);
        }

        .hero-title {
          font-size: 72px;
          font-weight: 800;
          letter-spacing: -2px;
          margin: 0 0 24px;
          line-height: 1.1;
        }
        .gradient-text {
          background: linear-gradient(135deg, #60a5fa, #a78bfa, #f472b6);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }
        .hero-subtitle {
          font-size: 20px;
          color: #94a3b8;
          max-width: 600px;
          margin: 0 auto 48px;
          line-height: 1.6;
        }

        .enter-btn {
          background: white;
          color: #0f172a;
          border: none;
          padding: 16px 48px;
          font-size: 18px;
          font-weight: 700;
          border-radius: 100px;
          cursor: pointer;
          display: inline-flex;
          align-items: center;
          gap: 12px;
          transition: all 0.3s cubic-bezier(0.2, 0.8, 0.2, 1);
          box-shadow: 0 0 20px rgba(255,255,255,0.2);
        }
        .enter-btn:hover {
          transform: translateY(-4px) scale(1.05);
          box-shadow: 0 0 40px rgba(255,255,255,0.4);
        }
        .enter-btn svg {
          transition: transform 0.3s ease;
        }
        .enter-btn:hover svg {
          transform: translateX(4px);
        }

        .features-grid {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 24px;
          margin-top: 80px;
        }
        .feature-card {
          background: rgba(255,255,255,0.03);
          border: 1px solid rgba(255,255,255,0.05);
          padding: 24px;
          border-radius: 24px;
          text-align: left;
          backdrop-filter: blur(10px);
          transition: transform 0.3s ease;
        }
        .feature-card:hover {
          transform: translateY(-5px);
          background: rgba(255,255,255,0.06);
        }
        .feature-card .icon {
          font-size: 32px;
          margin-bottom: 16px;
        }
        .feature-card h3 {
          margin: 0 0 8px;
          font-size: 18px;
          font-weight: 600;
        }
        .feature-card p {
          margin: 0;
          font-size: 14px;
          color: #94a3b8;
          line-height: 1.5;
        }
      `}</style>
    </div>,
    document.body
  )
}
