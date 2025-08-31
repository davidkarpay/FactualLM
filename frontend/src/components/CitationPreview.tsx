import React, { useState, useRef, useEffect } from 'react';
import type { ChatResponse } from '../api/chat';

interface CitationPreviewProps {
  citation: ChatResponse['citations'][0];
  children: React.ReactNode;
  className?: string;
}

interface PreviewPosition {
  top: number;
  left: number;
  visible: boolean;
}

export const CitationPreview: React.FC<CitationPreviewProps> = ({
  citation,
  children,
  className = ''
}) => {
  const [previewState, setPreviewState] = useState<PreviewPosition>({
    top: 0,
    left: 0,
    visible: false
  });
  const [showPreview, setShowPreview] = useState(false);
  const triggerRef = useRef<HTMLElement>(null);
  const previewRef = useRef<HTMLDivElement>(null);
  const hoverTimeoutRef = useRef<NodeJS.Timeout>();
  const hideTimeoutRef = useRef<NodeJS.Timeout>();

  const calculatePosition = (triggerElement: HTMLElement) => {
    const rect = triggerElement.getBoundingClientRect();
    const scrollX = window.pageXOffset || document.documentElement.scrollLeft;
    const scrollY = window.pageYOffset || document.documentElement.scrollTop;
    
    let top = rect.bottom + scrollY + 8;
    let left = rect.left + scrollX;
    
    // Adjust if preview would go off-screen
    if (left + 320 > window.innerWidth) {
      left = window.innerWidth - 320 - 10;
    }
    
    if (left < 10) {
      left = 10;
    }
    
    return { top, left };
  };

  const handleMouseEnter = () => {
    if (hideTimeoutRef.current) {
      clearTimeout(hideTimeoutRef.current);
    }
    
    hoverTimeoutRef.current = setTimeout(() => {
      if (triggerRef.current) {
        const position = calculatePosition(triggerRef.current);
        setPreviewState({
          ...position,
          visible: true
        });
        setShowPreview(true);
      }
    }, 300); // 300ms delay before showing
  };

  const handleMouseLeave = () => {
    if (hoverTimeoutRef.current) {
      clearTimeout(hoverTimeoutRef.current);
    }
    
    hideTimeoutRef.current = setTimeout(() => {
      setShowPreview(false);
      setPreviewState(prev => ({ ...prev, visible: false }));
    }, 200); // 200ms delay before hiding
  };

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      if (!showPreview) {
        handleMouseEnter();
      } else {
        handleMouseLeave();
      }
    } else if (event.key === 'Escape' && showPreview) {
      handleMouseLeave();
    }
  };

  // Clean up timeouts on unmount
  useEffect(() => {
    return () => {
      if (hoverTimeoutRef.current) {
        clearTimeout(hoverTimeoutRef.current);
      }
      if (hideTimeoutRef.current) {
        clearTimeout(hideTimeoutRef.current);
      }
    };
  }, []);

  return (
    <>
      {React.cloneElement(children as React.ReactElement, {
        ref: triggerRef,
        onMouseEnter: handleMouseEnter,
        onMouseLeave: handleMouseLeave,
        onKeyDown: handleKeyDown,
        className: `${className} citation-preview-trigger`,
        'data-has-preview': 'true'
      })}
      
      {showPreview && (
        <div
          ref={previewRef}
          className="citation-preview-popup"
          style={{
            position: 'absolute',
            top: previewState.top,
            left: previewState.left,
            zIndex: 1000
          }}
          onMouseEnter={() => {
            if (hideTimeoutRef.current) {
              clearTimeout(hideTimeoutRef.current);
            }
          }}
          onMouseLeave={handleMouseLeave}
          role="tooltip"
          aria-label={`Citation preview for ${citation.document_id}`}
        >
          <div className="citation-preview-content">
            <div className="citation-preview-header">
              <strong>{citation.document_id}</strong>
              <span className="citation-preview-page">Page {citation.page}</span>
            </div>
            <div className="citation-preview-text">
              "{citation.quote}"
            </div>
          </div>
        </div>
      )}
      
      <style jsx>{`
        .citation-preview-trigger:focus {
          outline: 2px solid #007bff;
          outline-offset: 2px;
        }
        
        .citation-preview-popup {
          background: white;
          border: 1px solid #ddd;
          border-radius: 8px;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
          max-width: 320px;
          padding: 0;
          font-size: 14px;
          opacity: ${showPreview ? '1' : '0'};
          visibility: ${showPreview ? 'visible' : 'hidden'};
          transition: opacity 0.2s ease, visibility 0.2s ease;
        }
        
        .citation-preview-content {
          padding: 12px 16px;
        }
        
        .citation-preview-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
          padding-bottom: 8px;
          border-bottom: 1px solid #eee;
        }
        
        .citation-preview-header strong {
          font-weight: 600;
          color: #333;
          font-size: 14px;
        }
        
        .citation-preview-page {
          color: #666;
          font-size: 12px;
        }
        
        .citation-preview-text {
          color: #555;
          line-height: 1.4;
          font-style: italic;
          max-height: 120px;
          overflow-y: auto;
        }
      `}</style>
    </>
  );
};