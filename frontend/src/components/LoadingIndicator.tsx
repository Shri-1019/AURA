
import './LoadingIndicator.css'

function LoadingIndicator() {
  return (
    <div className="loading-message">
      <div className="loading-avatar">✦</div>

      <div className="loading-content">
        <strong>AURA</strong>

        <div className="loading-dots">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>
    </div>
  )
}

export default LoadingIndicator

