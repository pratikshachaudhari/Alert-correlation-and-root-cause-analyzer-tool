"""CLI interface for alert analyzer - Phase 3 with HTML reports"""

import click
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import List

from .models import Alert, DeduplicationResult
from .deduplicator import deduplicate_alerts
from .correlator import correlate_alerts_by_time
from .rca_engine import analyze_incident
from .report_generator import generate_html_report
from .synthetic_data import generate_synthetic_alerts, save_alerts_to_file


@click.group()
def cli():
    """Alert Analyzer - Deduplication, Correlation & RCA Engine"""
    pass


@cli.command()
@click.option('--count', default=100, help='Number of synthetic alerts to generate')
def generate(count: int):
    """Generate synthetic alert data"""
    click.echo(f"🔄 Generating {count} synthetic alerts...")
    alerts = generate_synthetic_alerts(count)
    save_alerts_to_file(alerts, "alerts.json")
    click.echo(f"✅ Saved to alerts.json")


@cli.command()
@click.argument('filename', type=click.Path(exists=True))
def ingest(filename: str):
    """Ingest alerts from JSON file"""
    click.echo(f"📥 Ingesting alerts from {filename}...")
    
    try:
        with open(filename, 'r') as f:
            data = json.load(f)
        
        # Convert dicts to Alert objects
        alerts = []
        for alert_dict in data:
            try:
                # Parse timestamp
                if isinstance(alert_dict['timestamp'], str):
                    alert_dict['timestamp'] = datetime.fromisoformat(
                        alert_dict['timestamp'].replace('Z', '+00:00')
                    )
                alert = Alert(**alert_dict)
                alerts.append(alert)
            except Exception as e:
                click.echo(f"⚠️  Skipped malformed alert: {e}", err=True)
                continue
        
        if not alerts:
            click.echo("❌ No valid alerts found", err=True)
            sys.exit(1)
        
        # Store in temporary file for pipeline
        with open('.alerts_cache.json', 'w') as f:
            json.dump([a.model_dump(mode='json') for a in alerts], f)
        
        click.echo(f"✅ Ingested {len(alerts)} alerts")
        
    except Exception as e:
        click.echo(f"❌ Error ingesting alerts: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--threshold', default=0.7, type=float, help='Similarity threshold (0.0-1.0)')
@click.option('--output', default='incidents.json', help='Output file for incidents')
def deduplicate(threshold: float, output: str):
    """Deduplicate alerts and group into incidents"""
    click.echo(f"🔗 Deduplicating alerts with threshold={threshold}...")
    
    # Load from cache
    try:
        with open('.alerts_cache.json', 'r') as f:
            data = json.load(f)
        
        alerts = []
        for alert_dict in data:
            if isinstance(alert_dict['timestamp'], str):
                alert_dict['timestamp'] = datetime.fromisoformat(
                    alert_dict['timestamp'].replace('Z', '+00:00')
                )
            alerts.append(Alert(**alert_dict))
    except FileNotFoundError:
        click.echo("❌ No ingested alerts found. Run 'ingest' first.", err=True)
        sys.exit(1)
    
    # Deduplicate
    result = deduplicate_alerts(alerts, threshold=threshold)
    
    # Display results
    click.echo("")
    click.echo("=" * 60)
    click.echo(f"DEDUPLICATION RESULTS")
    click.echo("=" * 60)
    click.echo(f"Total alerts ingested:    {result.total_alerts}")
    click.echo(f"Unique incidents found:   {result.unique_incidents}")
    click.echo(f"Deduplication ratio:      {result.deduplication_ratio:.1f}x")
    click.echo(f"Processing time:          {result.processing_time_seconds:.3f}s")
    click.echo("=" * 60)
    click.echo("")
    
    # Show incident details
    for i, incident in enumerate(result.incidents, 1):
        click.echo(f"Incident {i}: {incident.incident_id}")
        click.echo(f"  Severity:         {incident.severity.upper()}")
        click.echo(f"  Alert count:      {incident.alert_count}")
        click.echo(f"  Root cause:       {incident.root_cause}")
        click.echo(f"  Confidence:       {incident.confidence:.1f}%")
        click.echo(f"  Services:         {', '.join(incident.affected_services) or 'unknown'}")
        click.echo(f"  Time window:      {incident.first_alert_time} → {incident.last_alert_time}")
        click.echo("")
    
    # Save to file
    with open(output, 'w') as f:
        json.dump(
            {
                'summary': {
                    'total_alerts': result.total_alerts,
                    'unique_incidents': result.unique_incidents,
                    'deduplication_ratio': result.deduplication_ratio,
                    'processing_time_seconds': result.processing_time_seconds,
                    'timestamp': datetime.now().isoformat()
                },
                'incidents': [incident.model_dump(mode='json') for incident in result.incidents]
            },
            f,
            indent=2,
            default=str
        )
    
    click.echo(f"💾 Incidents saved to {output}")


@cli.command()
@click.option('--window', default=5, type=int, help='Time window in minutes')
@click.option('--output', default='temporal_incidents.json', help='Output file')
def correlate(window: int, output: str):
    """Correlate alerts by time proximity"""
    click.echo(f"⏱️  Correlating alerts by {window}-minute time windows...")
    
    # Load from cache
    try:
        with open('.alerts_cache.json', 'r') as f:
            data = json.load(f)
        
        alerts = []
        for alert_dict in data:
            if isinstance(alert_dict['timestamp'], str):
                alert_dict['timestamp'] = datetime.fromisoformat(
                    alert_dict['timestamp'].replace('Z', '+00:00')
                )
            alerts.append(Alert(**alert_dict))
    except FileNotFoundError:
        click.echo("❌ No ingested alerts found. Run 'ingest' first.", err=True)
        sys.exit(1)
    
    # Correlate by time
    incidents = correlate_alerts_by_time(alerts, window_minutes=window)
    
    # Display results
    click.echo("")
    click.echo("=" * 60)
    click.echo(f"TEMPORAL CORRELATION RESULTS")
    click.echo("=" * 60)
    click.echo(f"Total alerts:             {len(alerts)}")
    click.echo(f"Incident groups:          {len(incidents)}")
    click.echo(f"Time window:              {window} minutes")
    click.echo("=" * 60)
    click.echo("")
    
    # Show incident details
    for i, (incident_id, details) in enumerate(incidents.items(), 1):
        click.echo(f"Incident {i}: {incident_id}")
        click.echo(f"  Alert count:      {details['alert_count']}")
        click.echo(f"  Severity:         {details['severity'].upper()}")
        click.echo(f"  Services:         {', '.join(details['affected_services'])}")
        click.echo(f"  Time span:        {details['time_span_seconds']:.1f}s")
        click.echo(f"  Primary alert:    {details['primary_message'][:60]}...")
        click.echo(f"  Relationships:    {len(details['relationships'])} relationships")
        click.echo("")
    
    # Save to file
    with open(output, 'w') as f:
        json.dump(incidents, f, indent=2, default=str)
    
    click.echo(f"💾 Temporal incidents saved to {output}")


@cli.command()
@click.option('--incident-id', default=None, help='Specific incident ID to analyze (optional)')
@click.option('--output', default='rca_report.json', help='Output file')
def analyze(incident_id: str, output: str):
    """Analyze incidents and determine root causes"""
    click.echo(f"🔍 Analyzing incidents for root causes...")
    
    # Load from cache
    try:
        with open('.alerts_cache.json', 'r') as f:
            data = json.load(f)
        
        alerts = []
        for alert_dict in data:
            if isinstance(alert_dict['timestamp'], str):
                alert_dict['timestamp'] = datetime.fromisoformat(
                    alert_dict['timestamp'].replace('Z', '+00:00')
                )
            alerts.append(Alert(**alert_dict))
    except FileNotFoundError:
        click.echo("❌ No ingested alerts found. Run 'ingest' first.", err=True)
        sys.exit(1)
    
    # First deduplicate to get incident groups
    result = deduplicate_alerts(alerts, threshold=0.7)
    
    # Analyze each incident
    rca_results = []
    
    click.echo("")
    click.echo("=" * 60)
    click.echo(f"ROOT CAUSE ANALYSIS RESULTS")
    click.echo("=" * 60)
    click.echo("")
    
    for i, incident in enumerate(result.incidents, 1):
        # Get the actual alert objects for this incident
        incident_alerts = [a for a in alerts if a.id in incident.alert_ids]
        
        # Analyze
        root_cause, confidence, actions = analyze_incident(incident_alerts)
        
        click.echo(f"Incident {i}: {incident.incident_id}")
        click.echo(f"  Alerts:           {incident.alert_count}")
        click.echo(f"  Root cause:       {root_cause}")
        click.echo(f"  Confidence:       {confidence:.1f}%")
        click.echo(f"  Recommended actions:")
        for action in actions[:3]:  # Show top 3 actions
            click.echo(f"    - {action}")
        click.echo("")
        
        rca_results.append({
            "incident_id": incident.incident_id,
            "alert_count": incident.alert_count,
            "severity": incident.severity,
            "root_cause": root_cause,
            "confidence": confidence,
            "recommended_actions": actions,
            "alert_ids": incident.alert_ids,
            "time_span_seconds": (incident.last_alert_time - incident.first_alert_time).total_seconds(),
            "first_alert": incident.first_alert_time.isoformat(),
            "last_alert": incident.last_alert_time.isoformat(),
            "affected_services": incident.affected_services
        })
    
    # Save to file
    with open(output, 'w') as f:
        json.dump({
            "summary": {
                "total_incidents": len(rca_results),
                "timestamp": datetime.now().isoformat()
            },
            "incidents": rca_results
        }, f, indent=2)
    
    click.echo(f"💾 RCA report saved to {output}")


@cli.command()
@click.option('--output', default='incident_report.html', help='Output HTML file')
def report(output: str):
    """Generate HTML incident report"""
    click.echo(f"📊 Generating HTML report...")
    
    # Load from cache
    try:
        with open('.alerts_cache.json', 'r') as f:
            data = json.load(f)
        
        alerts = []
        for alert_dict in data:
            if isinstance(alert_dict['timestamp'], str):
                alert_dict['timestamp'] = datetime.fromisoformat(
                    alert_dict['timestamp'].replace('Z', '+00:00')
                )
            alerts.append(Alert(**alert_dict))
    except FileNotFoundError:
        click.echo("❌ No ingested alerts found. Run 'ingest' first.", err=True)
        sys.exit(1)
    
    # Deduplicate
    result = deduplicate_alerts(alerts, threshold=0.7)
    
    # Analyze each incident for RCA
    rca_results = []
    for incident in result.incidents:
        incident_alerts = [a for a in alerts if a.id in incident.alert_ids]
        root_cause, confidence, actions = analyze_incident(incident_alerts)
        
        rca_results.append({
            "incident_id": incident.incident_id,
            "alert_count": incident.alert_count,
            "severity": incident.severity,
            "root_cause": root_cause,
            "confidence": confidence,
            "recommended_actions": actions,
            "alert_ids": incident.alert_ids,
            "time_span_seconds": (incident.last_alert_time - incident.first_alert_time).total_seconds(),
            "first_alert": incident.first_alert_time.isoformat(),
            "last_alert": incident.last_alert_time.isoformat(),
            "affected_services": incident.affected_services
        })
    
    # Generate HTML
    try:
        generate_html_report(
            rca_results,
            result.total_alerts,
            result.deduplication_ratio,
            result.processing_time_seconds,
            output
        )
        click.echo(f"✅ HTML report generated: {output}")
        click.echo(f"📖 Open in browser: file://{Path(output).absolute()}")
    except Exception as e:
        click.echo(f"❌ Error generating report: {e}", err=True)
        sys.exit(1)


@cli.command()
def version():
    """Show version"""
    click.echo("Alert Analyzer v0.3.0 (Phase 3 - HTML Reports & Tests)")


if __name__ == '__main__':
    cli()
