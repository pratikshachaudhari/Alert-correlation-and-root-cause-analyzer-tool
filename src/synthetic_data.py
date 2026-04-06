"""Generate synthetic alert data for testing without external APIs"""

import json
import random
from datetime import datetime, timedelta
from uuid import uuid4


def generate_synthetic_alerts(count: int = 100) -> list:
    """
    Generate realistic fake alerts that simulate Datadog, Splunk, and Prometheus.
    Includes intentional duplicates/similar alerts for deduplication testing.
    """
    
    base_time = datetime.now() - timedelta(hours=2)
    alerts = []
    
    # Define alert templates with variations
    alert_scenarios = [
        {
            "name": "CPU High",
            "messages": [
                "CPU usage > 90% on prod-api-01",
                "High CPU detected on prod-api-01",
                "prod-api-01: CPU at 95%",
                "CPU threshold exceeded: prod-api-01",
                "Process consuming 92% CPU on api server",
            ],
            "sources": ["datadog", "prometheus", "datadog"],
            "severity": "critical",
            "tags": {"environment": "prod", "service": "api", "region": "us-east-1"},
            "count": 12
        },
        {
            "name": "Memory High",
            "messages": [
                "Memory usage > 85% on prod-api-02",
                "High memory on prod-api-02: 88%",
                "prod-api-02 memory threshold exceeded",
                "Memory alert: prod-api-02 at 87%",
            ],
            "sources": ["datadog", "splunk", "prometheus"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "api", "region": "us-west-2"},
            "count": 10
        },
        {
            "name": "Database Connection",
            "messages": [
                "Database connection pool exhausted on prod-db",
                "PostgreSQL: connection limit reached",
                "DB connection timeout on prod-db",
                "Database: too many connections (251/250)",
                "Postgres connection pool saturated",
            ],
            "sources": ["splunk", "datadog", "custom"],
            "severity": "critical",
            "tags": {"environment": "prod", "service": "database", "region": "us-east-1"},
            "count": 15
        },
        {
            "name": "Network Latency",
            "messages": [
                "API response time > 2s from prod-api-03",
                "High latency detected: 2.5s response time",
                "prod-api-03: P95 latency 2300ms",
                "Response time threshold exceeded",
            ],
            "sources": ["datadog", "prometheus"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "api", "region": "eu-west-1"},
            "count": 8
        },
        {
            "name": "Disk Space",
            "messages": [
                "Disk usage > 90% on prod-worker-01",
                "Storage almost full: 92% on prod-worker-01",
                "prod-worker-01: disk space critical",
                "Disk capacity alert: 93% used",
            ],
            "sources": ["splunk", "prometheus"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "worker", "region": "us-east-1"},
            "count": 9
        },
        {
            "name": "Service Error Rate",
            "messages": [
                "Error rate > 5% on prod-api service",
                "High error rate: 6% on API",
                "API error rate threshold exceeded (5.2%)",
                "Service prod-api: 5.8% of requests failing",
            ],
            "sources": ["datadog", "splunk"],
            "severity": "critical",
            "tags": {"environment": "prod", "service": "api", "region": "us-east-1"},
            "count": 16
        },
        {
            "name": "Queue Depth",
            "messages": [
                "Message queue backlog: 5000 messages on prod-queue",
                "Queue depth critical: 5200 pending messages",
                "RabbitMQ queue backup on prod-queue",
                "Message processing lagging: 5100 in queue",
            ],
            "sources": ["splunk", "custom"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "queue", "region": "us-east-1"},
            "count": 7
        },
        {
            "name": "Replication Lag",
            "messages": [
                "Database replication lag: 15s on prod-db-replica",
                "MySQL replication lag > 10s",
                "Replication delay on replica: 12s",
            ],
            "sources": ["splunk", "prometheus"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "database", "region": "us-west-2"},
            "count": 6
        },
        {
            "name": "Cache Miss Rate",
            "messages": [
                "Cache miss rate > 20% on prod-redis",
                "Redis cache hit ratio dropped to 78%",
                "High cache miss rate detected: 22%",
            ],
            "sources": ["datadog"],
            "severity": "info",
            "tags": {"environment": "prod", "service": "cache", "region": "us-east-1"},
            "count": 5
        },
        {
            "name": "SSL Certificate",
            "messages": [
                "SSL certificate expiring in 7 days",
                "Certificate renewal needed: prod.example.com expires in 168 hours",
                "TLS certificate expires soon on prod API",
            ],
            "sources": ["custom", "splunk"],
            "severity": "warning",
            "tags": {"environment": "prod", "service": "api", "region": "global"},
            "count": 4
        },
    ]
    
    # Generate alerts from scenarios
    current_time = base_time
    for scenario in alert_scenarios:
        for i in range(scenario["count"]):
            message = random.choice(scenario["messages"])
            source = random.choice(scenario["sources"])
            
            # Add slight time offset for temporal correlation testing
            current_time += timedelta(seconds=random.randint(1, 30))
            
            alert = {
                "id": f"{source[:3]}-{str(uuid4())[:8]}",
                "source": source,
                "timestamp": current_time.isoformat() + "Z",
                "severity": scenario["severity"],
                "message": message,
                "tags": {**scenario["tags"], "scenario": scenario["name"]},
                "metric_value": round(random.uniform(50, 99), 2) if "High" in scenario["name"] else None
            }
            alerts.append(alert)
    
    # Shuffle to mix scenarios
    random.shuffle(alerts)
    
    return alerts[:count]


def save_alerts_to_file(alerts: list, filename: str = "alerts.json"):
    """Save alerts to JSON file"""
    with open(filename, 'w') as f:
        json.dump(alerts, f, indent=2)
    print(f"✅ Generated {len(alerts)} synthetic alerts → {filename}")


if __name__ == "__main__":
    # Generate and save 100 synthetic alerts
    alerts = generate_synthetic_alerts(100)
    save_alerts_to_file(alerts)
