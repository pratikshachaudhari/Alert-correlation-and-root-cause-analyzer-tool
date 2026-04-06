"""Temporal correlation - groups alerts by time proximity"""

from typing import List, Dict, Tuple
from datetime import datetime, timedelta
from .models import Alert, CorrelatedIncident
from uuid import uuid4


class TemporalCorrelator:
    """
    Groups alerts by time windows.
    Alerts that occur close together are likely related to the same incident.
    """
    
    def __init__(self, window_minutes: int = 5):
        """
        Args:
            window_minutes: Time window in minutes to group alerts
        """
        self.window_minutes = window_minutes
    
    def correlate(self, alerts: List[Alert]) -> List[List[Alert]]:
        """
        Groups alerts into time windows.
        
        Args:
            alerts: List of Alert objects (should be sorted by timestamp)
            
        Returns:
            List of alert groups, each representing a time window
        """
        if not alerts:
            return []
        
        # Sort by timestamp
        sorted_alerts = sorted(alerts, key=lambda a: a.timestamp)
        
        groups = []
        current_group = [sorted_alerts[0]]
        window_start = sorted_alerts[0].timestamp
        
        for alert in sorted_alerts[1:]:
            # Check if alert is within the current time window
            time_diff = (alert.timestamp - window_start).total_seconds() / 60
            
            if time_diff <= self.window_minutes:
                # Alert is within window, add to current group
                current_group.append(alert)
            else:
                # Alert is outside window, start new group
                groups.append(current_group)
                current_group = [alert]
                window_start = alert.timestamp
        
        # Don't forget the last group
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def correlate_with_relationships(self, alerts: List[Alert]) -> Dict[str, Dict]:
        """
        Groups alerts and identifies relationships between them.
        
        Args:
            alerts: List of Alert objects
            
        Returns:
            Dict mapping incident_id to incident details with relationships
        """
        groups = self.correlate(alerts)
        incidents = {}
        
        for group in groups:
            incident_id = f"inc-{str(uuid4())[:8]}"
            
            # Find relationships within the group
            relationships = self._find_relationships(group)
            
            # Determine primary alert (most severe or first)
            severity_order = {"critical": 3, "warning": 2, "info": 1}
            primary_alert = max(group, key=lambda a: severity_order.get(a.severity, 0))
            
            incidents[incident_id] = {
                "alert_count": len(group),
                "primary_alert": primary_alert.id,
                "primary_message": primary_alert.message,
                "severity": primary_alert.severity,
                "time_span_seconds": (group[-1].timestamp - group[0].timestamp).total_seconds(),
                "alerts": [a.id for a in group],
                "relationships": relationships,
                "affected_services": list(set(a.tags.get("service", "unknown") for a in group)),
                "first_alert": group[0].timestamp.isoformat(),
                "last_alert": group[-1].timestamp.isoformat(),
            }
        
        return incidents
    
    def _find_relationships(self, alerts: List[Alert]) -> List[Dict]:
        """
        Identifies relationships between alerts in a group.
        E.g., "High CPU → High Memory → Service Error"
        """
        relationships = []
        
        # Simple rule: if alerts are from different services, they're related
        services = set(a.tags.get("service", "unknown") for a in alerts)
        
        for i in range(len(alerts) - 1):
            current = alerts[i]
            next_alert = alerts[i + 1]
            
            time_diff = (next_alert.timestamp - current.timestamp).total_seconds()
            
            relationship = {
                "from_alert": current.id,
                "to_alert": next_alert.id,
                "time_diff_seconds": time_diff,
                "from_service": current.tags.get("service", "unknown"),
                "to_service": next_alert.tags.get("service", "unknown"),
                "type": self._classify_relationship(current, next_alert)
            }
            relationships.append(relationship)
        
        return relationships
    
    def _classify_relationship(self, alert1: Alert, alert2: Alert) -> str:
        """Classifies the type of relationship between two alerts"""
        msg1 = alert1.message.lower()
        msg2 = alert2.message.lower()
        
        # Cascade: high resource → service error
        if any(x in msg1 for x in ["cpu", "memory", "disk"]) and \
           any(x in msg2 for x in ["error", "crash", "fail"]):
            return "cascade"
        
        # Propagation: same issue on different services
        if alert1.tags.get("service") != alert2.tags.get("service"):
            return "propagation"
        
        # Repeat: similar alerts from same service
        if alert1.tags.get("service") == alert2.tags.get("service"):
            return "repeat"
        
        return "unknown"


def correlate_alerts_by_time(alerts: List[Alert], window_minutes: int = 5) -> Dict[str, Dict]:
    """Convenience function to correlate alerts by time"""
    correlator = TemporalCorrelator(window_minutes=window_minutes)
    return correlator.correlate_with_relationships(alerts)
