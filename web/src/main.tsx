/**
 * ═══════════════════════════════════════════════════════════════════════
 * main.tsx — React Application Entry Point
 * ═══════════════════════════════════════════════════════════════════════
 * Mounts the root <App /> component into the DOM element with id "root".
 * This is the very first file that runs when the frontend loads.
 *
 * Imports:
 *   - index.css: Global styles (fonts, colors, layout resets)
 *   - App.tsx: The root component that manages routing, auth, and layout
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */

import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

// Mount the React app into the #root div defined in index.html
ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
        <App />
    </React.StrictMode>
);
