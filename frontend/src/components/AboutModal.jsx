import { X } from 'lucide-react';
import './LstExplainerModal.css';
import './AboutModal.css';

export default function AboutModal({ onClose }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card modal-card--large glass-panel" role="dialog" aria-modal="true"
        aria-label="About TAPAS" onClick={event => event.stopPropagation()}>
        <button className="modal-close" onClick={onClose} aria-label="Close"><X size={18} /></button>
        <h2>About TAPAS</h2>
        <p>Thermal Analysis &amp; Planning for Adaptive Sustainability</p>
        <ol>
          <li>Select a city and open Hotspot Explorer to view Landsat surface temperatures or exploratory Gi* results.</li>
          <li>Click an observed grid or a hotspot cluster to carry its location into Heat Drivers and Cooling Simulator.</li>
          <li>Review the assumed surfaces and costs, compare feasible portfolios and generate a planning report.</li>
        </ol>
        <p>Bundled Landsat values lack independent pixel-level QA. C1 demo results use synthetic data. Conditional plans require field verification before implementation.</p>
      </div>
    </div>
  );
}
