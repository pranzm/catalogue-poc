/**
 * ═══════════════════════════════════════════════════════════════════════
 * HelpModal.tsx — In-App Help & Documentation Modal
 * ═══════════════════════════════════════════════════════════════════════
 * Displays a modal overlay with two tabs:
 *   - "How to Use" — step-by-step guide for the catalogue generation workflow
 *   - "FAQ" — common questions about images, columns, and customization
 *
 * Styled with dark theme (#1e293b) matching the application's sidebar.
 * Includes self-contained CSS via <style> tags.
 *
 * Props:
 *   onClose: () => void — closes the modal
 *
 * OWNER: pranz.m(pranjalMedhi)
 * ═══════════════════════════════════════════════════════════════════════
 */
import { useState } from 'react'

interface HelpModalProps {
    onClose: () => void
}

export default function HelpModal({ onClose }: HelpModalProps) {
    const [activeTab, setActiveTab] = useState<'guide' | 'faq'>('guide')

    return (
        <div className="help-modal-overlay">
            <div className="help-modal">
                <div className="hm-header">
                    <h2>Help & Documentation</h2>
                    <button className="hm-close" onClick={onClose} title="Close Help">×</button>
                </div>

                <div className="hm-tabs">
                    <button
                        className={`hm-tab ${activeTab === 'guide' ? 'active' : ''}`}
                        onClick={() => setActiveTab('guide')}
                    >
                        How to Use
                    </button>
                    <button
                        className={`hm-tab ${activeTab === 'faq' ? 'active' : ''}`}
                        onClick={() => setActiveTab('faq')}
                    >
                        FAQ
                    </button>
                </div>

                <div className="hm-content">
                    {activeTab === 'guide' ? (
                        <div className="hm-scroll">
                            <h3>Catalogue Generation Workflow</h3>
                            <ol>
                                <li>
                                    <strong>Prepare Excel Data</strong>
                                    <p>Ensure your Excel file has a <em>Master</em> sheet with columns for <code>Category</code>, <code>Sub Category</code>, <code>SAP CODE</code>, and <code>Final Image High Res Link</code>.</p>
                                </li>
                                <li>
                                    <strong>Upload File</strong>
                                    <p>Click <strong style={{ color: '#60a5fa' }}>📊 Generate Catalogue</strong> and select your Excel file.</p>
                                </li>
                                <li>
                                    <strong>Review Hierarchy</strong>
                                    <p>The system will scan your file and show a breakdown of Categories and Subcategories found.</p>
                                </li>
                                <li>
                                    <strong>Configure Pages</strong>
                                    <p>Select which page types you want to include in the final PDF.</p>
                                </li>
                                <li>
                                    <strong>Generate PDF</strong>
                                    <p>Click "Generate PDF" to download the complete catalogue with images embedded.</p>
                                </li>
                            </ol>
                        </div>
                    ) : (
                        <div className="hm-scroll">
                            <div className="faq-item">
                                <h4>My images are missing in the PDF. Why?</h4>
                                <p>Ensure images are <strong>embedded directly</strong> in the Excel file next to the product rows, or that the image codes in the "Final Image High Res Link" column match the uploaded assets.</p>
                            </div>
                            <div className="faq-item">
                                <h4>Can I change the page titles?</h4>
                                <p>Currently, page titles are standardized as "Category Page", "Sub Category Page", and "Product Landing Page".</p>
                            </div>
                            <div className="faq-item">
                                <h4>What columns are required?</h4>
                                <p>Minimum requirements: <code>Category</code>, <code>Sub Category</code>, and <code>SAP CODE</code>. For pricing, include <code>MRP ROI</code> or <code>MRP SOUTH</code>.</p>
                            </div>
                            <div className="faq-item">
                                <h4>How do I edit the template design?</h4>
                                <p>This version uses an auto-generated layout. To customize the design, you would need to modifying the `page_templates.py` backend service.</p>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            <style>{`
                .help-modal-overlay {
                    position: fixed;
                    inset: 0;
                    background: rgba(0, 0, 0, 0.7);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    z-index: 1100;
                }
                .help-modal {
                    background: #1e293b;
                    border-radius: 12px;
                    width: 90%;
                    max-width: 600px;
                    height: 70vh;
                    display: flex;
                    flex-direction: column;
                    box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
                    color: #e2e8f0;
                }
                .hm-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    padding: 20px 24px;
                    border-bottom: 1px solid #334155;
                }
                .hm-header h2 { margin: 0; font-size: 20px; color: #f1f5f9; }
                .hm-close {
                    background: none;
                    border: none;
                    font-size: 28px;
                    color: #94a3b8;
                    cursor: pointer;
                }
                .hm-close:hover { color: #f1f5f9; }
                
                .hm-tabs {
                    display: flex;
                    border-bottom: 1px solid #334155;
                    background: #0f172a;
                }
                .hm-tab {
                    flex: 1;
                    padding: 16px;
                    background: transparent;
                    border: none;
                    color: #94a3b8;
                    cursor: pointer;
                    font-weight: 600;
                    border-bottom: 2px solid transparent;
                }
                .hm-tab.active {
                    color: #60a5fa;
                    border-bottom-color: #60a5fa;
                    background: #1e293b;
                }
                
                .hm-content {
                    flex: 1;
                    overflow: hidden;
                    padding: 24px;
                }
                .hm-scroll {
                    height: 100%;
                    overflow-y: auto;
                    padding-right: 8px;
                }
                
                .hm-scroll h3 { margin-top: 0; color: #60a5fa; }
                .hm-scroll ol { padding-left: 20px; line-height: 1.6; }
                .hm-scroll li { margin-bottom: 16px; color: #cbd5e1; }
                .hm-scroll p { margin: 4px 0 0; font-size: 14px; color: #94a3b8; }
                
                .faq-item { margin-bottom: 24px; }
                .faq-item h4 { margin: 0 0 8px; color: #e2e8f0; font-size: 15px; }
                .faq-item p { margin: 0; color: #94a3b8; font-size: 14px; line-height: 1.5; }
                
                code {
                    background: #0f172a;
                    padding: 2px 6px;
                    border-radius: 4px;
                    font-family: monospace;
                    font-size: 12px;
                    border: 1px solid #334155;
                }
            `}</style>
        </div>
    )
}
