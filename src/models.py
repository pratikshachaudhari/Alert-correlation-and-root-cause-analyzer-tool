"""Data models for alerts and incidents"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict


class Alert(BaseModel):
    """Represents a single alert from any source (Datadog, Splunk, Prometheus)"""
    
    id: str = Field(..., description="Unique alert ID")
    source: str = Field(..., description="Source system: datadog, splunk, prometheus")
    timestamp: datetime = Field(..., description="When the alert fired")
    severity: str = Field(..., description="critical, warning, info")
    message: str = Field(..., description="Alert message/description")
    tags: Dict[str, str] = Field(default_factory=dict, description="Metadata tags")
    metric_value: Optional[float] = Field(None, description="Metric value if applicable")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "dd-12345",
                "source": "datadog",
                "timestamp": "2025-04-06T14:32:10Z",
                "severity": "critical",
                "message": "CPU usage > 90% on prod-api-01",
                "tags": {"environment": "prod", "service": "api"},
                "metric_value": 95.2
            }
        }


class CorrelatedIncident(BaseModel):
    """Group of related alerts representing a single incident"""
    
    incident_id: str = Field(..., description="Unique incident ID")
    root_cause: Optional[str] = Field(None, description="Guessed root cause")
    confidence: float = Field(default=0.0, description="Confidence score 0-100")
    alert_ids: List[str] = Field(default_factory=list, description="Related alert IDs")
    alert_count: int = Field(default=0, description="Number of alerts in this incident")
    first_alert_time: Optional[datetime] = Field(None, description="Earliest alert timestamp")
    last_alert_time: Optional[datetime] = Field(None, description="Latest alert timestamp")
    severity: str = Field(default="info", description="Highest severity in group")
    affected_services: List[str] = Field(default_factory=list, description="Services impacted")
    
    class Config:
        json_schema_extra = {
            "example": {
                "incident_id": "inc-001",
                "root_cause": "Database connection pool exhausted",
                "confidence": 85,
                "alert_ids": ["dd-12345", "dd-12346", "splunk-789"],
                "alert_count": 3,
                "severity": "critical",
                "affected_services": ["api", "worker"]
            }
        }


class DeduplicationResult(BaseModel):
    """Result of alert deduplication process"""
    
    total_alerts: int = Field(..., description="Total alerts processed")
    unique_incidents: int = Field(..., description="Number of unique incidents found")
    deduplication_ratio: float = Field(..., description="Ratio of reduction")
    incidents: List[CorrelatedIncident] = Field(default_factory=list, description="Grouped incidents")
    processing_time_seconds: float = Field(default=0.0, description="Time taken to process")
    
    class Config:
        json_schema_extra = {
            "example": {
                "total_alerts": 100,
                "unique_incidents": 5,
                "deduplication_ratio": 20.0,
                "incidents": [],
                "processing_time_seconds": 0.342
            }
        }
