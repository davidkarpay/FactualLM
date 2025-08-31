import React, { useState, useCallback } from 'react';
import type { TimelineFilters as TimelineFiltersType } from '../api/timeline';

interface TimelineFiltersProps {
  filters: TimelineFiltersType;
  onFiltersChange: (filters: TimelineFiltersType) => void;
  onReset: () => void;
}

const SOURCE_TYPES = [
  { value: 'STATE_DISCOVERY', label: 'State Discovery' },
  { value: 'INVESTIGATION', label: 'Investigation' },
  { value: 'DEFENSE_INTERNAL', label: 'Defense Internal' }
];

export const TimelineFilters: React.FC<TimelineFiltersProps> = ({ 
  filters, 
  onFiltersChange, 
  onReset 
}) => {
  const [localFilters, setLocalFilters] = useState<TimelineFiltersType>(filters);
  const [showSourceDropdown, setShowSourceDropdown] = useState(false);

  const handleLocalFilterChange = useCallback((key: keyof TimelineFiltersType, value: any) => {
    setLocalFilters(prev => ({ ...prev, [key]: value }));
  }, []);

  const handleApplyFilters = useCallback(() => {
    onFiltersChange(localFilters);
  }, [localFilters, onFiltersChange]);

  const handleReset = useCallback(() => {
    setLocalFilters({});
    onReset();
  }, [onReset]);

  const handleSourceTypeSelect = useCallback((sourceType: string) => {
    handleLocalFilterChange('source_type', sourceType);
    setShowSourceDropdown(false);
  }, [handleLocalFilterChange]);

  return (
    <div className="timeline-filters">
      <div className="filters-row">
        {/* Source Type Filter */}
        <div className="filter-group">
          <label htmlFor="source-type-filter">Source Type:</label>
          <div className="source-type-dropdown">
            <button
              id="source-type-filter"
              data-testid="filter-source_type"
              className="filter-button"
              onClick={() => setShowSourceDropdown(!showSourceDropdown)}
              aria-expanded={showSourceDropdown}
              aria-haspopup="listbox"
            >
              {localFilters.source_type ? 
                SOURCE_TYPES.find(s => s.value === localFilters.source_type)?.label || localFilters.source_type
                : 'All Sources'
              }
              <span className="dropdown-arrow">▼</span>
            </button>
            
            {showSourceDropdown && (
              <div className="source-dropdown-menu" role="listbox">
                <button 
                  role="option"
                  className="source-option"
                  onClick={() => handleSourceTypeSelect('')}
                >
                  All Sources
                </button>
                {SOURCE_TYPES.map(sourceType => (
                  <button
                    key={sourceType.value}
                    role="option"
                    className="source-option"
                    onClick={() => handleSourceTypeSelect(sourceType.value)}
                  >
                    {sourceType.label}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Date Range Filters */}
        <div className="filter-group">
          <label htmlFor="date-from">From Date:</label>
          <input
            id="date-from"
            type="date"
            aria-label="From date"
            value={localFilters.date_from || ''}
            onChange={(e) => handleLocalFilterChange('date_from', e.target.value)}
          />
        </div>

        <div className="filter-group">
          <label htmlFor="date-to">To Date:</label>
          <input
            id="date-to"
            type="date"
            aria-label="To date"
            value={localFilters.date_to || ''}
            onChange={(e) => handleLocalFilterChange('date_to', e.target.value)}
          />
        </div>

        {/* Actor Search */}
        <div className="filter-group">
          <label htmlFor="actor-search">Actor:</label>
          <input
            id="actor-search"
            type="text"
            placeholder="Search by actor name..."
            aria-label="Actor search"
            value={localFilters.actor || ''}
            onChange={(e) => handleLocalFilterChange('actor', e.target.value)}
          />
        </div>

        {/* Confidence Filter */}
        <div className="filter-group">
          <label htmlFor="confidence-min">Min Confidence:</label>
          <input
            id="confidence-min"
            type="number"
            min="0"
            max="1"
            step="0.1"
            aria-label="Minimum confidence"
            value={localFilters.confidence_min || ''}
            onChange={(e) => handleLocalFilterChange('confidence_min', e.target.value ? parseFloat(e.target.value) : undefined)}
          />
        </div>
      </div>

      {/* Action Buttons */}
      <div className="filters-actions">
        <button 
          className="apply-filters-btn"
          onClick={handleApplyFilters}
          aria-label="Apply filters"
        >
          Apply Filters
        </button>
        <button 
          className="reset-filters-btn"
          onClick={handleReset}
          aria-label="Reset filters"
        >
          Reset Filters
        </button>
      </div>

      <style jsx>{`
        .timeline-filters {
          background: #f8f9fa;
          padding: 20px;
          border-radius: 8px;
          margin-bottom: 20px;
        }

        .filters-row {
          display: flex;
          flex-wrap: wrap;
          gap: 15px;
          margin-bottom: 15px;
        }

        .filter-group {
          display: flex;
          flex-direction: column;
          min-width: 150px;
        }

        .filter-group label {
          font-weight: bold;
          font-size: 12px;
          color: #333;
          margin-bottom: 5px;
        }

        .filter-group input {
          padding: 8px 12px;
          border: 1px solid #ddd;
          border-radius: 4px;
          font-size: 14px;
        }

        .filter-group input:focus {
          outline: none;
          border-color: #007bff;
        }

        .source-type-dropdown {
          position: relative;
        }

        .filter-button {
          width: 100%;
          padding: 8px 12px;
          border: 1px solid #ddd;
          border-radius: 4px;
          background: white;
          cursor: pointer;
          font-size: 14px;
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .filter-button:hover {
          border-color: #007bff;
        }

        .dropdown-arrow {
          font-size: 10px;
          transition: transform 0.2s;
        }

        .source-dropdown-menu {
          position: absolute;
          top: 100%;
          left: 0;
          right: 0;
          background: white;
          border: 1px solid #ddd;
          border-radius: 4px;
          box-shadow: 0 2px 8px rgba(0,0,0,0.15);
          z-index: 1000;
          max-height: 200px;
          overflow-y: auto;
        }

        .source-option {
          width: 100%;
          padding: 8px 12px;
          border: none;
          background: white;
          cursor: pointer;
          font-size: 14px;
          text-align: left;
        }

        .source-option:hover {
          background: #f8f9fa;
        }

        .filters-actions {
          display: flex;
          gap: 10px;
        }

        .apply-filters-btn,
        .reset-filters-btn {
          padding: 10px 20px;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
          font-weight: bold;
        }

        .apply-filters-btn {
          background: #007bff;
          color: white;
        }

        .apply-filters-btn:hover {
          background: #0056b3;
        }

        .reset-filters-btn {
          background: #6c757d;
          color: white;
        }

        .reset-filters-btn:hover {
          background: #545b62;
        }
      `}</style>
    </div>
  );
};