"""HTML report generator for incidents and RCA results"""

from jinja2 import Template
from datetime import datetime
from typing import List, Dict
from .models import Alert, CorrelatedIncident


class HTMLReportGenerator:
    """Generates beautiful HTML incident reports"""
    
    def __init__(self):
        self.html_template = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Incident Report - {{ report_title }}</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 40px 20px;
            color: #333;
        }
        .container {
            max-width: 1000px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }
        .header h1 {
            font-size: 32px;
            margin-bottom: 10px;
        }
        .header p {
            font-size: 14px;
            opacity: 0.9;
        }
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 40px;
            background: #f8f9fa;
            border-bottom: 1px solid #e0e0e0;
        }
        .metric {
            background: white;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }
        .metric-label {
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .metric-value {
            font-size: 28px;
            font-weight: bold;
            color: #667eea;
            margin-top: 8px;
        }
        .incidents {
            padding: 40px;
        }
        .incident-card {
            background: #f8f9fa;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            padding: 24px;
            margin-bottom: 24px;
        }
        .incident-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 16px;
        }
        .incident-id {
            font-size: 14px;
            color: #667eea;
            font-weight: bold;
            font-family: monospace;
        }
        .severity-badge {
            display: inline-block;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
        }
        .severity-critical {
            background: #ff4757;
            color: white;
        }
        .severity-warning {
            background: #ffa502;
            color: white;
        }
        .severity-info {
            background: #2ed573;
            color: white;
        }
        .incident-title {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 12px;
            color: #333;
        }
        .incident-meta {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 16px;
            margin-bottom: 16px;
            padding-bottom: 16px;
            border-bottom: 1px solid #e0e0e0;
        }
        .meta-item {
            font-size: 13px;
        }
        .meta-label {
            color: #666;
            font-weight: bold;
        }
        .meta-value {
            color: #333;
            margin-top: 4px;
        }
        .rca-section {
            background: white;
            padding: 16px;
            border-radius: 6px;
            margin-bottom: 12px;
        }
        .rca-title {
            font-size: 14px;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 8px;
        }
        .rca-content {
            font-size: 13px;
            line-height: 1.6;
            color: #333;
        }
        .actions-list {
            list-style: none;
            padding-left: 0;
        }
        .actions-list li {
            padding: 8px 0;
            font-size: 13px;
            color: #333;
            border-bottom: 1px solid #f0f0f0;
        }
        .actions-list li:before {
            content: "✓ ";
            color: #2ed573;
            font-weight: bold;
            margin-right: 8px;
        }
        .alert-list {
            background: white;
            border-radius: 6px;
            overflow: hidden;
        }
        .alert-item {
            padding: 12px;
            border-bottom: 1px solid #f0f0f0;
            font-size: 12px;
            font-family: monospace;
            color: #666;
        }
        .alert-item:last-child {
            border-bottom: none;
        }
        .timeline {
            font-size: 12px;
            color: #666;
            padding: 12px;
            background: white;
            border-radius: 6px;
        }
        .footer {
            background: #f8f9fa;
            padding: 20px 40px;
            text-align: center;
            font-size: 12px;
            color: #999;
            border-top: 1px solid #e0e0e0;
        }
        .confidence-bar {
            width: 100%;
            height: 6px;
            background: #e0e0e0;
            border-radius: 3px;
            overflow: hidden;
            margin-top: 4px;
        }
        .confidence-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            width: var(--confidence);
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ report_title }}</h1>
            <p>Generated: {{ timestamp }}</p>
        </div>

        <div class="summary">
            <div class="metric">
                <div class="metric-label">Total Alerts</div>
                <div class="metric-value">{{ total_alerts }}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Unique Incidents</div>
                <div class="metric-value">{{ unique_incidents }}</div>
            </div>
            <div class="metric">
                <div class="metric-label">Dedup Ratio</div>
                <div class="metric-value">{{ dedup_ratio }}x</div>
            </div>
            <div class="metric">
                <div class="metric-label">Processing Time</div>
                <div class="metric-value">{{ processing_time }}s</div>
            </div>
        </div>

        <div class="incidents">
            {% for incident in incidents %}
            <div class="incident-card">
                <div class="incident-header">
                    <div class="incident-id">{{ incident.incident_id }}</div>
                    <span class="severity-badge severity-{{ incident.severity | lower }}">
                        {{ incident.severity }}
                    </span>
                </div>

                <div class="incident-title">
                    {{ incident.root_cause if incident.root_cause else 'Unknown Cause' }}
                </div>

                <div class="incident-meta">
                    <div class="meta-item">
                        <div class="meta-label">Alerts</div>
                        <div class="meta-value">{{ incident.alert_count }}</div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-label">Services</div>
                        <div class="meta-value">{{ incident.affected_services | join(', ') or 'N/A' }}</div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-label">Time Window</div>
                        <div class="meta-value">{{ incident.time_span }}s</div>
                    </div>
                    <div class="meta-item">
                        <div class="meta-label">Confidence</div>
                        <div class="meta-value">{{ incident.confidence }}%</div>
                    </div>
                </div>

                <div class="rca-section">
                    <div class="rca-title">Root Cause Analysis</div>
                    <div class="rca-content">
                        <p><strong>Primary Cause:</strong> {{ incident.root_cause if incident.root_cause else 'Unable to determine' }}</p>
                        <div class="confidence-bar">
                            <div class="confidence-fill" style="--confidence: {{ incident.confidence }}%"></div>
                        </div>
                        <p style="margin-top: 8px; font-size: 12px;">Confidence: {{ incident.confidence }}%</p>
                    </div>
                </div>

                {% if incident.recommended_actions %}
                <div class="rca-section">
                    <div class="rca-title">Recommended Actions</div>
                    <ul class="actions-list">
                        {% for action in incident.recommended_actions[:5] %}
                        <li>{{ action }}</li>
                        {% endfor %}
                    </ul>
                </div>
                {% endif %}

                <div class="rca-section">
                    <div class="rca-title">Timeline</div>
                    <div class="timeline">
                        First Alert: {{ incident.first_alert }}<br>
                        Last Alert: {{ incident.last_alert }}<br>
                        Duration: {{ incident.time_span }} seconds
                    </div>
                </div>

                <div class="rca-section">
                    <div class="rca-title">Related Alerts ({{ incident.alert_count }})</div>
                    <div class="alert-list">
                        {% for alert_id in incident.alert_ids[:10] %}
                        <div class="alert-item">{{ alert_id }}</div>
                        {% endfor %}
                        {% if incident.alert_ids|length > 10 %}
                        <div class="alert-item" style="color: #999;">
                            +{{ incident.alert_ids|length - 10 }} more alerts
                        </div>
                        {% endif %}
                    </div>
                </div>
            </div>
            {% endfor %}
        </div>

        <div class="footer">
            <p>Alert Analyzer v0.2.0 | Generated on {{ timestamp }}</p>
        </div>
    </div>
</body>
</html>
        """
    
    def generate_report(self, 
                       incidents: List[Dict],
                       total_alerts: int,
                       dedup_ratio: float,
                       processing_time: float) -> str:
        """
        Generates HTML report from incident data.
        
        Args:
            incidents: List of incident dictionaries
            total_alerts: Total number of alerts processed
            dedup_ratio: Deduplication ratio
            processing_time: Processing time in seconds
            
        Returns:
            HTML string
        """
        
        # Process incidents for template
        processed_incidents = []
        for incident in incidents:
            processed_incidents.append({
                'incident_id': incident.get('incident_id', 'unknown'),
                'severity': incident.get('severity', 'info'),
                'root_cause': incident.get('root_cause', 'Unknown'),
                'confidence': incident.get('confidence', 0),
                'alert_count': incident.get('alert_count', 0),
                'affected_services': incident.get('affected_services', []),
                'first_alert': incident.get('first_alert', 'N/A'),
                'last_alert': incident.get('last_alert', 'N/A'),
                'time_span': incident.get('time_span_seconds', 0),
                'alert_ids': incident.get('alert_ids', []),
                'recommended_actions': incident.get('recommended_actions', [])
            })
        
        # Render template
        template = Template(self.html_template)
        html = template.render(
            report_title="Incident Analysis Report",
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            total_alerts=total_alerts,
            unique_incidents=len(incidents),
            dedup_ratio=f"{dedup_ratio:.1f}",
            processing_time=f"{processing_time:.3f}",
            incidents=processed_incidents
        )
        
        return html
    
    def save_report(self, html: str, filename: str = "incident_report.html"):
        """Save HTML report to file"""
        with open(filename, 'w') as f:
            f.write(html)
        return filename


def generate_html_report(incidents: List[Dict], 
                        total_alerts: int,
                        dedup_ratio: float,
                        processing_time: float,
                        output_file: str = "incident_report.html") -> str:
    """Convenience function to generate and save HTML report"""
    generator = HTMLReportGenerator()
    html = generator.generate_report(incidents, total_alerts, dedup_ratio, processing_time)
    generator.save_report(html, output_file)
    return output_file
