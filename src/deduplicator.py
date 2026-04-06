"""Alert deduplication engine - groups similar alerts into incidents"""

import json
import time
from typing import List, Dict
from datetime import datetime
from uuid import uuid4
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import DBSCAN
import numpy as np

from .models import Alert, CorrelatedIncident, DeduplicationResult


class AlertDeduplicator:
    """
    Deduplicates alerts by:
    1. Converting alert messages to TF-IDF vectors
    2. Computing cosine similarity between alerts
    3. Clustering similar alerts using DBSCAN
    4. Grouping clustered alerts into incidents
    """
    
    def __init__(self, similarity_threshold: float = 0.7):
        """
        Args:
            similarity_threshold: Alerts with similarity >= this are considered the same (0.0-1.0)
        """
        self.similarity_threshold = similarity_threshold
        self.vectorizer = TfidfVectorizer(
            max_features=100,
            stop_words='english',
            lowercase=True,
            min_df=1
        )
    
    def deduplicate(self, alerts: List[Alert]) -> DeduplicationResult:
        """
        Main deduplication logic.
        
        Args:
            alerts: List of Alert objects to deduplicate
            
        Returns:
            DeduplicationResult with grouped incidents
        """
        start_time = time.time()
        
        if not alerts:
            return DeduplicationResult(
                total_alerts=0,
                unique_incidents=0,
                deduplication_ratio=0.0,
                incidents=[],
                processing_time_seconds=0.0
            )
        
        # Extract messages for vectorization
        messages = [alert.message for alert in alerts]
        
        # Convert messages to TF-IDF vectors
        try:
            vectors = self.vectorizer.fit_transform(messages)
        except Exception as e:
            print(f"❌ Error vectorizing alerts: {e}")
            return DeduplicationResult(
                total_alerts=len(alerts),
                unique_incidents=len(alerts),
                deduplication_ratio=1.0,
                incidents=self._alerts_to_incidents(alerts, None),
                processing_time_seconds=time.time() - start_time
            )
        
        # Compute cosine similarity matrix
        similarity_matrix = cosine_similarity(vectors)
        
        # Convert similarity to distance (1 - similarity)
        distance_matrix = 1 - similarity_matrix

        # Ensure no negative values
        distance_matrix = np.maximum(distance_matrix, 0)
        
        # Cluster using DBSCAN
        # eps = distance threshold, min_samples = minimum points in cluster
        clustering = DBSCAN(
            eps=1 - self.similarity_threshold,
            min_samples=1,
            metric='precomputed'
        )
        labels = clustering.fit_predict(distance_matrix)
        
        # Group alerts by cluster label
        clusters: Dict[int, List[Alert]] = {}
        for idx, label in enumerate(labels):
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(alerts[idx])
        
        # Convert clusters to incidents
        incidents = self._clusters_to_incidents(clusters)
        
        processing_time = time.time() - start_time
        
        # Calculate metrics
        dedup_ratio = (len(alerts) / len(incidents)) if incidents else 1.0
        
        return DeduplicationResult(
            total_alerts=len(alerts),
            unique_incidents=len(incidents),
            deduplication_ratio=dedup_ratio,
            incidents=incidents,
            processing_time_seconds=processing_time
        )
    
    def _clusters_to_incidents(self, clusters: Dict[int, List[Alert]]) -> List[CorrelatedIncident]:
        """Convert alert clusters to CorrelatedIncident objects"""
        incidents = []
        
        for cluster_id, cluster_alerts in clusters.items():
            if not cluster_alerts:
                continue
            
            # Sort by timestamp
            cluster_alerts.sort(key=lambda a: a.timestamp)
            
            # Extract metadata
            alert_ids = [alert.id for alert in cluster_alerts]
            severity_order = {"critical": 3, "warning": 2, "info": 1}
            max_severity = max(cluster_alerts, key=lambda a: severity_order.get(a.severity, 0)).severity
            
            # Extract unique services from tags
            services = set()
            for alert in cluster_alerts:
                if "service" in alert.tags:
                    services.add(alert.tags["service"])
            
            # Guess root cause based on alert messages
            root_cause = self._guess_root_cause(cluster_alerts)
            confidence = self._compute_confidence(cluster_alerts)
            
            incident = CorrelatedIncident(
                incident_id=f"inc-{str(uuid4())[:8]}",
                root_cause=root_cause,
                confidence=confidence,
                alert_ids=alert_ids,
                alert_count=len(cluster_alerts),
                first_alert_time=cluster_alerts[0].timestamp,
                last_alert_time=cluster_alerts[-1].timestamp,
                severity=max_severity,
                affected_services=list(services)
            )
            incidents.append(incident)
        
        return incidents
    
    def _alerts_to_incidents(self, alerts: List[Alert], labels: np.ndarray) -> List[CorrelatedIncident]:
        """Fallback: convert alerts to incidents without clustering"""
        return [
            CorrelatedIncident(
                incident_id=f"inc-{str(uuid4())[:8]}",
                root_cause=None,
                confidence=0.0,
                alert_ids=[alert.id],
                alert_count=1,
                first_alert_time=alert.timestamp,
                last_alert_time=alert.timestamp,
                severity=alert.severity,
                affected_services=[alert.tags.get("service", "unknown")]
            )
            for alert in alerts
        ]
    
    def _guess_root_cause(self, alerts: List[Alert]) -> str:
        """Simple rule-based root cause guessing"""
        messages = " ".join([alert.message.lower() for alert in alerts])
        
        # Rule-based pattern matching
        patterns = {
            "Database": ["database", "db", "connection pool", "query", "timeout", "lock"],
            "Network": ["network", "timeout", "unreachable", "connection refused", "dns"],
            "CPU": ["cpu", "high cpu", "process", "load"],
            "Memory": ["memory", "oom", "heap", "out of memory"],
            "Disk": ["disk", "storage", "capacity", "space"],
            "Service Crash": ["crash", "segmentation fault", "panic", "fatal"],
            "Rate Limiting": ["rate limit", "throttle", "quota"],
            "Unknown": []
        }
        
        for cause, keywords in patterns.items():
            if any(keyword in messages for keyword in keywords):
                return cause
        
        return "Unknown"
    
    def _compute_confidence(self, alerts: List[Alert]) -> float:
        """
        Confidence score based on:
        - Number of alerts (more = higher confidence)
        - Severity level (critical > warning > info)
        - Time proximity (closer together = higher confidence)
        """
        score = 0.0
        
        # Factor 1: Count (more alerts = higher confidence)
        count_score = min(len(alerts) / 5, 1.0) * 30
        
        # Factor 2: Severity (critical is most confident)
        severity_scores = {"critical": 30, "warning": 20, "info": 10}
        max_severity = max(alerts, key=lambda a: severity_scores.get(a.severity, 0)).severity
        severity_score = severity_scores.get(max_severity, 0)
        
        # Factor 3: Time proximity
        if len(alerts) > 1:
            time_diffs = []
            for i in range(len(alerts) - 1):
                diff = (alerts[i + 1].timestamp - alerts[i].timestamp).total_seconds()
                time_diffs.append(diff)
            
            avg_diff = sum(time_diffs) / len(time_diffs)
            # Alerts within 60 seconds = high confidence
            time_score = max(0, 40 * (1 - (avg_diff / 300)))
        else:
            time_score = 0
        
        score = count_score + severity_score + time_score
        return min(score, 100)


def deduplicate_alerts(alerts: List[Alert], threshold: float = 0.7) -> DeduplicationResult:
    """Convenience function to deduplicate alerts"""
    deduplicator = AlertDeduplicator(similarity_threshold=threshold)
    return deduplicator.deduplicate(alerts)
