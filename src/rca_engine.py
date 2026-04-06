"""Root Cause Analysis (RCA) Engine - identifies likely causes of incidents"""

from typing import List, Dict, Tuple
from .models import Alert
import re


class RCAEngine:
    """
    Analyzes alerts to determine root cause using:
    1. Pattern matching (keywords in messages)
    2. Alert sequence analysis
    3. Heuristic scoring
    4. Confidence calculation
    """
    
    def __init__(self):
        """Initialize RCA patterns and rules"""
        
        # Pattern definitions: (cause_name, keywords, severity_boost, confidence_base)
        self.patterns = {
            "Database Connection Pool Exhausted": {
                "keywords": ["database", "connection pool", "db", "postgres", "mysql", "connection limit", "too many connections"],
                "confidence_base": 85,
                "related_patterns": ["High Latency", "Service Error"]
            },
            "High CPU Usage": {
                "keywords": ["cpu", "high cpu", "process consuming", "load average"],
                "confidence_base": 80,
                "related_patterns": ["Memory High", "Service Error", "High Latency"]
            },
            "Memory Exhaustion": {
                "keywords": ["memory", "oom", "heap", "out of memory", "ram"],
                "confidence_base": 80,
                "related_patterns": ["High CPU Usage", "Service Crash", "Service Error"]
            },
            "Disk Space Critical": {
                "keywords": ["disk", "storage", "capacity", "space", "filesystem"],
                "confidence_base": 75,
                "related_patterns": ["Database Connection Pool Exhausted", "Service Error"]
            },
            "Service Crash": {
                "keywords": ["crash", "segmentation fault", "panic", "fatal", "died", "crashed"],
                "confidence_base": 95,
                "related_patterns": ["High CPU Usage", "Memory Exhaustion"]
            },
            "Network Connectivity": {
                "keywords": ["network", "timeout", "unreachable", "connection refused", "dns", "route"],
                "confidence_base": 80,
                "related_patterns": ["Service Error", "High Latency"]
            },
            "High Latency": {
                "keywords": ["latency", "response time", "slow", "timeout", "delay"],
                "confidence_base": 70,
                "related_patterns": ["Database Connection Pool Exhausted", "High CPU Usage", "Network Connectivity"]
            },
            "Service Error": {
                "keywords": ["error", "exception", "fail", "failed", "failure", "5xx", "500"],
                "confidence_base": 75,
                "related_patterns": ["High CPU Usage", "Memory Exhaustion", "Database Connection Pool Exhausted"]
            },
            "Rate Limiting": {
                "keywords": ["rate limit", "throttle", "quota", "too many requests", "429"],
                "confidence_base": 85,
                "related_patterns": ["High Latency", "Service Error"]
            },
            "Certificate Expiration": {
                "keywords": ["ssl", "certificate", "tls", "expires", "expir"],
                "confidence_base": 90,
                "related_patterns": []
            },
            "Replication Lag": {
                "keywords": ["replication", "replica", "lag", "replicat"],
                "confidence_base": 80,
                "related_patterns": ["High Latency", "Database Connection Pool Exhausted"]
            }
        }
    
    def analyze(self, alerts: List[Alert]) -> Tuple[str, float, List[str]]:
        """
        Analyzes a group of alerts to determine root cause.
        
        Args:
            alerts: List of Alert objects
            
        Returns:
            Tuple of (root_cause, confidence, recommended_actions)
        """
        if not alerts:
            return "Unknown", 0.0, []
        
        # Combine all alert messages
        combined_message = " ".join([a.message.lower() for a in alerts])
        
        # Find matching patterns
        matched_patterns = self._find_patterns(combined_message)
        
        if not matched_patterns:
            return "Unknown", 0.0, self._generic_actions()
        
        # Pick the best match
        best_cause, best_confidence = matched_patterns[0]
        
        # Boost confidence based on alert count and severity
        confidence = self._boost_confidence(best_cause, alerts, best_confidence)
        
        # Get recommended actions
        actions = self._recommend_actions(best_cause, alerts)
        
        return best_cause, confidence, actions
    
    def _find_patterns(self, message: str) -> List[Tuple[str, float]]:
        """
        Finds matching patterns in the message.
        Returns sorted by confidence (highest first).
        """
        matches = []
        
        for cause, pattern_info in self.patterns.items():
            keywords = pattern_info["keywords"]
            confidence_base = pattern_info["confidence_base"]
            
            # Count how many keywords match
            keyword_matches = sum(1 for kw in keywords if kw in message)
            
            if keyword_matches > 0:
                # Confidence scales with keyword matches
                confidence = confidence_base * (keyword_matches / len(keywords))
                matches.append((cause, confidence))
        
        # Sort by confidence descending
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches
    
    def _boost_confidence(self, cause: str, alerts: List[Alert], base_confidence: float) -> float:
        """
        Boosts confidence based on:
        1. Number of alerts (more = higher confidence)
        2. Alert severity (critical > warning > info)
        3. Time proximity (closer together = higher confidence)
        """
        score = base_confidence
        
        # Factor 1: Alert count (max boost 10%)
        count_boost = min(len(alerts) / 10, 0.1) * 100
        
        # Factor 2: Severity (max boost 15%)
        severity_scores = {"critical": 15, "warning": 10, "info": 5}
        max_severity = max(alerts, key=lambda a: severity_scores.get(a.severity, 0)).severity
        severity_boost = severity_scores.get(max_severity, 0)
        
        # Factor 3: Time proximity (max boost 10%)
        if len(alerts) > 1:
            time_diffs = []
            for i in range(len(alerts) - 1):
                diff = (alerts[i + 1].timestamp - alerts[i].timestamp).total_seconds()
                time_diffs.append(diff)
            
            avg_diff = sum(time_diffs) / len(time_diffs)
            # Alerts within 30 seconds = full boost
            time_boost = max(0, 10 * (1 - (avg_diff / 300)))
        else:
            time_boost = 0
        
        score = min(base_confidence + count_boost + severity_boost + time_boost, 100)
        return score
    
    def _recommend_actions(self, cause: str, alerts: List[Alert]) -> List[str]:
        """Recommends actions based on the identified root cause"""
        
        actions_map = {
            "Database Connection Pool Exhausted": [
                "Increase database connection pool size",
                "Review and optimize slow queries",
                "Check for connection leaks in application",
                "Monitor active connections in real-time",
                "Consider connection pooling middleware (PgBouncer, ProxySQL)"
            ],
            "High CPU Usage": [
                "Identify high-CPU processes using 'top' or cloud metrics",
                "Profile application to find CPU-intensive code",
                "Scale horizontally (add more instances)",
                "Optimize algorithms or database queries",
                "Check for runaway background processes"
            ],
            "Memory Exhaustion": [
                "Identify memory-leaking processes",
                "Review recent deployments for memory regressions",
                "Increase instance memory or scale horizontally",
                "Clear cache and restart services if needed",
                "Monitor garbage collection metrics"
            ],
            "Disk Space Critical": [
                "Delete old logs or archived data",
                "Increase disk capacity",
                "Review what's consuming disk space (du -sh)",
                "Clean up temporary files",
                "Configure log rotation if not already enabled"
            ],
            "Service Crash": [
                "Check application logs for stack traces",
                "Review recent code deployments",
                "Restart the service",
                "Check for resource exhaustion (CPU, memory, disk)",
                "Escalate to development team immediately"
            ],
            "Network Connectivity": [
                "Check network connectivity between services",
                "Verify DNS resolution is working",
                "Check firewall rules and security groups",
                "Review network latency metrics",
                "Test connectivity with ping/traceroute"
            ],
            "High Latency": [
                "Check database performance (slow queries)",
                "Verify network is not saturated",
                "Review application profiling data",
                "Check if caching layer is working",
                "Scale services handling the traffic"
            ],
            "Service Error": [
                "Check application error logs",
                "Review recent code changes",
                "Verify dependencies are available",
                "Check rate limiting and quotas",
                "Restart affected services"
            ],
            "Rate Limiting": [
                "Review current rate limit configuration",
                "Identify client(s) exceeding limits",
                "Temporarily increase rate limits if safe",
                "Implement better caching strategy",
                "Optimize endpoints to reduce request volume"
            ],
            "Certificate Expiration": [
                "Renew SSL/TLS certificate immediately",
                "Update certificate on load balancer/reverse proxy",
                "Set up automated certificate renewal (Let's Encrypt)",
                "Verify certificate is deployed across all services",
                "Monitor certificate expiration dates going forward"
            ],
            "Replication Lag": [
                "Check replica performance (CPU, disk I/O)",
                "Review network bandwidth to replica",
                "Optimize queries on primary database",
                "Check for long-running transactions",
                "Consider using faster storage for replica"
            ]
        }
        
        return actions_map.get(cause, self._generic_actions())
    
    def _generic_actions(self) -> List[str]:
        """Generic troubleshooting steps"""
        return [
            "Check recent deployments or configuration changes",
            "Review application and system logs",
            "Monitor resource utilization (CPU, memory, disk, network)",
            "Check for dependency/service availability",
            "Verify network connectivity and firewalls"
        ]


def analyze_incident(alerts: List[Alert]) -> Tuple[str, float, List[str]]:
    """Convenience function to analyze alerts and get RCA"""
    engine = RCAEngine()
    return engine.analyze(alerts)
