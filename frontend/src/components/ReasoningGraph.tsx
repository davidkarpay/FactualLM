import React, { useState, useRef, useEffect, useCallback } from 'react';
import { ChatResponse } from '../api/chat';

interface ReasoningGraphProps {
  graph: ChatResponse['reasoning_graph'];
  onOpenCitation?: (node: GraphNode) => void;
}

interface GraphNode {
  id: string;
  type: 'passage' | 'fact' | 'event';
  label: string;
  x?: number;
  y?: number;
}

interface GraphEdge {
  from: string;
  to: string;
}

export const ReasoningGraph: React.FC<ReasoningGraphProps> = ({ graph, onOpenCitation }) => {
  const [focusedNodeIndex, setFocusedNodeIndex] = useState(0);
  const nodeRefs = useRef<Map<string, HTMLButtonElement>>(new Map());
  const containerRef = useRef<HTMLDivElement>(null);
  // Simple layout algorithm for demonstration
  const layoutNodes = (nodes: GraphNode[], edges: GraphEdge[]): GraphNode[] => {
    const nodeTypes: Record<string, GraphNode[]> = {
      passage: [],
      fact: [],
      event: []
    };

    // Group nodes by type
    nodes.forEach(node => {
      nodeTypes[node.type] = nodeTypes[node.type] || [];
      nodeTypes[node.type].push(node);
    });

    const result: GraphNode[] = [];
    let yOffset = 50;
    const layerHeight = 120;
    const nodeSpacing = 150;

    // Layout in layers: passage -> fact -> event
    ['passage', 'fact', 'event'].forEach(type => {
      const typeNodes = nodeTypes[type] || [];
      const startX = Math.max(50, (800 - (typeNodes.length - 1) * nodeSpacing) / 2);

      typeNodes.forEach((node, index) => {
        result.push({
          ...node,
          x: startX + index * nodeSpacing,
          y: yOffset
        });
      });

      if (typeNodes.length > 0) {
        yOffset += layerHeight;
      }
    });

    return result;
  };

  const layoutedNodes = layoutNodes(graph.nodes as GraphNode[], graph.edges);
  
  const getNodeColor = (type: string): string => {
    switch (type) {
      case 'passage': return '#e3f2fd';
      case 'fact': return '#f3e5f5';
      case 'event': return '#e8f5e8';
      default: return '#f5f5f5';
    }
  };

  const getNodeBorderColor = (type: string): string => {
    switch (type) {
      case 'passage': return '#2196f3';
      case 'fact': return '#9c27b0';
      case 'event': return '#4caf50';
      default: return '#999';
    }
  };

  // Get connected nodes for a given node
  const getConnections = (nodeId: string): string[] => {
    const connections: string[] = [];
    graph.edges.forEach(edge => {
      if (edge.from === nodeId) {
        const toNode = layoutedNodes.find(n => n.id === edge.to);
        if (toNode) connections.push(toNode.label);
      }
    });
    return connections;
  };

  // Handle keyboard navigation
  const handleKeyDown = useCallback((event: React.KeyboardEvent, nodeIndex: number) => {
    const currentLayerNodes = layoutedNodes.filter(n => 
      n.type === layoutedNodes[nodeIndex].type
    );
    const currentIndexInLayer = currentLayerNodes.findIndex(n => 
      n.id === layoutedNodes[nodeIndex].id
    );
    
    let newIndex = nodeIndex;
    
    switch (event.key) {
      case 'ArrowRight': {
        event.preventDefault();
        // Move to next node in same layer, wrap around
        const nextIndexInLayer = (currentIndexInLayer + 1) % currentLayerNodes.length;
        const nextNode = currentLayerNodes[nextIndexInLayer];
        newIndex = layoutedNodes.findIndex(n => n.id === nextNode.id);
        break;
      }
      
      case 'ArrowLeft': {
        event.preventDefault();
        // Move to previous node in same layer, wrap around
        const prevIndexInLayer = currentIndexInLayer === 0 
          ? currentLayerNodes.length - 1 
          : currentIndexInLayer - 1;
        const prevNode = currentLayerNodes[prevIndexInLayer];
        newIndex = layoutedNodes.findIndex(n => n.id === prevNode.id);
        break;
      }
      
      case 'ArrowDown': {
        event.preventDefault();
        // Move to next layer
        const nodeTypes = ['passage', 'fact', 'event'];
        const currentTypeIndex = nodeTypes.indexOf(layoutedNodes[nodeIndex].type);
        if (currentTypeIndex < nodeTypes.length - 1) {
          const nextType = nodeTypes[currentTypeIndex + 1];
          const nextLayerNodes = layoutedNodes.filter(n => n.type === nextType);
          if (nextLayerNodes.length > 0) {
            newIndex = layoutedNodes.findIndex(n => n.id === nextLayerNodes[0].id);
          }
        }
        break;
      }
      
      case 'ArrowUp': {
        event.preventDefault();
        // Move to previous layer
        const nodeTypes = ['passage', 'fact', 'event'];
        const currentTypeIndex = nodeTypes.indexOf(layoutedNodes[nodeIndex].type);
        if (currentTypeIndex > 0) {
          const prevType = nodeTypes[currentTypeIndex - 1];
          const prevLayerNodes = layoutedNodes.filter(n => n.type === prevType);
          if (prevLayerNodes.length > 0) {
            newIndex = layoutedNodes.findIndex(n => n.id === prevLayerNodes[0].id);
          }
        }
        break;
      }
      
      case 'Enter':
      case ' ': {
        event.preventDefault();
        const node = layoutedNodes[nodeIndex];
        if (node.type === 'passage' && onOpenCitation) {
          onOpenCitation(node);
        }
        break;
      }
    }
    
    if (newIndex !== nodeIndex) {
      setFocusedNodeIndex(newIndex);
      const newNode = layoutedNodes[newIndex];
      const buttonRef = nodeRefs.current.get(newNode.id);
      buttonRef?.focus();
    }
  }, [layoutedNodes, onOpenCitation]);

  // Set initial focus when graph appears
  useEffect(() => {
    if (layoutedNodes.length > 0) {
      const firstNode = layoutedNodes[0];
      const buttonRef = nodeRefs.current.get(firstNode.id);
      // Small delay to ensure DOM is ready
      setTimeout(() => buttonRef?.focus(), 100);
    }
  }, [layoutedNodes.length]);

  const svgHeight = Math.max(300, layoutedNodes.length > 0 ? Math.max(...layoutedNodes.map(n => n.y || 0)) + 100 : 300);

  if (layoutedNodes.length === 0) {
    return (
      <div className="reasoning-graph">
        <p className="no-graph">No reasoning graph available</p>
        <style jsx>{`
          .reasoning-graph {
            background: #fafafa;
            border-radius: 6px;
            padding: 15px;
          }
          .no-graph {
            text-align: center;
            color: #666;
            font-style: italic;
            margin: 20px 0;
          }
        `}</style>
      </div>
    );
  }

  return (
    <div 
      ref={containerRef}
      className="reasoning-graph"
      role="navigation"
      aria-label="Reasoning Graph"
      aria-live="polite"
    >
          <div className="graph-legend">
            <div className="legend-item">
              <span className="legend-dot passage"></span>
              <span>Passages</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot fact"></span>
              <span>Facts</span>
            </div>
            <div className="legend-item">
              <span className="legend-dot event"></span>
              <span>Events</span>
            </div>
          </div>

      <svg width="100%" height={svgHeight} className="graph-svg" aria-hidden="true">
            {/* Render edges first (behind nodes) */}
            {graph.edges.map((edge, index) => {
              const fromNode = layoutedNodes.find(n => n.id === edge.from);
              const toNode = layoutedNodes.find(n => n.id === edge.to);
              
              if (!fromNode || !toNode) return null;

              return (
                <g key={index}>
                  <defs>
                    <marker
                      id={`arrowhead-${index}`}
                      markerWidth="10"
                      markerHeight="7"
                      refX="9"
                      refY="3.5"
                      orient="auto"
                    >
                      <polygon
                        points="0 0, 10 3.5, 0 7"
                        fill="#666"
                      />
                    </marker>
                  </defs>
                  
                  <line
                    x1={fromNode.x! + 60} // Offset to node center
                    y1={fromNode.y! + 25}
                    x2={toNode.x! + 60}
                    y2={toNode.y! + 25}
                    stroke="#666"
                    strokeWidth="2"
                    markerEnd={`url(#arrowhead-${index})`}
                  />
                </g>
              );
            })}

            {/* Render nodes */}
            {layoutedNodes.map((node, index) => (
              <g key={node.id}>
                <rect
                  x={node.x}
                  y={node.y}
                  width="120"
                  height="50"
                  fill={getNodeColor(node.type)}
                  stroke={getNodeBorderColor(node.type)}
                  strokeWidth="2"
                  rx="6"
                  className={focusedNodeIndex === index ? 'graph-node-focused' : ''}
                />
                
                <text
                  x={node.x! + 60}
                  y={node.y! + 15}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="bold"
                  fill="#333"
                >
                  {node.type.toUpperCase()}
                </text>
                
                <text
                  x={node.x! + 60}
                  y={node.y! + 30}
                  textAnchor="middle"
                  fontSize="9"
                  fill="#666"
                >
                  {node.label.length > 15 ? node.label.substring(0, 15) + '...' : node.label}
                </text>
                
                <text
                  x={node.x! + 60}
                  y={node.y! + 42}
                  textAnchor="middle"
                  fontSize="8"
                  fill="#999"
                >
                  {node.id}
                </text>
              </g>
            ))}
      </svg>

      {/* Invisible buttons for keyboard navigation */}
      <div className="graph-nodes-keyboard" aria-label="Graph nodes for keyboard navigation">
        {layoutedNodes.map((node, index) => {
          const connections = getConnections(node.id);
          const connectionText = connections.length > 0 
            ? `Connects to: ${connections.join(', ')}` 
            : 'No outgoing connections';
          
          return (
            <button
              key={node.id}
              ref={(el) => {
                if (el) nodeRefs.current.set(node.id, el);
              }}
              className={`graph-node-button ${focusedNodeIndex === index ? 'graph-node-focused' : ''}`}
              style={{
                position: 'absolute',
                left: node.x,
                top: node.y,
                width: '120px',
                height: '50px',
                opacity: 0,
                cursor: node.type === 'passage' ? 'pointer' : 'default'
              }}
              tabIndex={index === focusedNodeIndex ? 0 : -1}
              aria-label={`${node.type}: ${node.label}`}
              aria-describedby={`node-desc-${node.id}`}
              onKeyDown={(e) => handleKeyDown(e, index)}
              onClick={() => {
                if (node.type === 'passage' && onOpenCitation) {
                  onOpenCitation(node);
                }
              }}
              onFocus={() => setFocusedNodeIndex(index)}
            />
          );
        })}
        
        {/* Hidden descriptions for screen readers */}
        {layoutedNodes.map((node) => {
          const connections = getConnections(node.id);
          const connectionText = connections.length > 0 
            ? `Connects to: ${connections.join(', ')}` 
            : 'No outgoing connections';
          
          return (
            <span
              key={`desc-${node.id}`}
              id={`node-desc-${node.id}`}
              className="sr-only"
            >
              {connectionText}
            </span>
          );
        })}
      </div>

      <style jsx>{`
        .reasoning-graph {
          background: #fafafa;
          border-radius: 6px;
          padding: 15px;
          position: relative;
        }

        .no-graph {
          text-align: center;
          color: #666;
          font-style: italic;
          margin: 20px 0;
        }

        .graph-legend {
          display: flex;
          gap: 20px;
          margin-bottom: 15px;
          justify-content: center;
        }

        .legend-item {
          display: flex;
          align-items: center;
          gap: 5px;
          font-size: 12px;
        }

        .legend-dot {
          width: 12px;
          height: 12px;
          border-radius: 2px;
          border: 1px solid;
        }

        .legend-dot.passage {
          background: #e3f2fd;
          border-color: #2196f3;
        }

        .legend-dot.fact {
          background: #f3e5f5;
          border-color: #9c27b0;
        }

        .legend-dot.event {
          background: #e8f5e8;
          border-color: #4caf50;
        }

        .graph-svg {
          border: 1px solid #e0e0e0;
          border-radius: 4px;
          background: white;
        }

        .graph-nodes-keyboard {
          position: absolute;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          pointer-events: none;
        }

        .graph-node-button {
          pointer-events: all;
          background: transparent;
          border: 2px solid transparent;
          border-radius: 6px;
          transition: all 0.2s ease;
        }

        .graph-node-button:focus,
        .graph-node-button.graph-node-focused {
          outline: 2px solid #007bff;
          outline-offset: 2px;
          opacity: 1 !important;
          background: rgba(0, 123, 255, 0.1);
        }

        .graph-node-focused {
          filter: drop-shadow(0 0 4px rgba(0, 123, 255, 0.5));
        }

        .sr-only {
          position: absolute;
          width: 1px;
          height: 1px;
          padding: 0;
          margin: -1px;
          overflow: hidden;
          clip: rect(0, 0, 0, 0);
          white-space: nowrap;
          border: 0;
        }
      `}</style>
    </div>
  );
};