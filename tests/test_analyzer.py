"""Unit tests for alert analyzer components"""

import pytest
from datetime import datetime, timedelta
from src.models import Alert, CorrelatedIncident, DeduplicationResult
from src.deduplicator import AlertDeduplicator, deduplicate_alerts
from src.correlator import TemporalCorrelator, correlate_alerts_by_time
from src.rca_engine import RCAEngine, analyze_incident


# Fixtures

@pytest.fixture
def sample_alerts():
    """Create sample alerts for testing"""
    base_time = datetime.now()
    return [
        Alert(
            id="alert-1",
            source="datadog",
            timestamp=base_time,
            severity="critical",
            message="CPU usage > 90% on prod-api-01",
            tags={"environment": "prod", "service": "api"},
            metric_value=95.0
        ),
        Alert(
            id="alert-2",
            source="datadog",
            timestamp=base_time + timedelta(seconds=30),
            severity="critical",
            message="High CPU detected on prod-api-01",
            tags={"environment": "prod", "service": "api"},
            metric_value=94.0
        ),
        Alert(
            id="alert-3",
            source="splunk",
            timestamp=base_time + timedelta(seconds=60),
            severity="warning",
            message="Memory usage > 85% on prod-db",
            tags={"environment": "prod", "service": "database"},
            metric_value=88.0
        ),
        Alert(
            id="alert-4",
            source="prometheus",
            timestamp=base_time + timedelta(minutes=10),
            severity="critical",
            message="Database connection pool exhausted",
            tags={"environment": "prod", "service": "database"},
            metric_value=None
        ),
    ]


@pytest.fixture
def empty_alerts():
    """Empty alert list"""
    return []


# Deduplicator Tests

class TestAlertDeduplicator:
    
    def test_deduplicator_initialization(self):
        """Test deduplicator can be initialized"""
        dedup = AlertDeduplicator(similarity_threshold=0.7)
        assert dedup.similarity_threshold == 0.7
    
    def test_deduplicator_empty_alerts(self, empty_alerts):
        """Test deduplicator handles empty alert list"""
        dedup = AlertDeduplicator()
        result = dedup.deduplicate(empty_alerts)
        
        assert result.total_alerts == 0
        assert result.unique_incidents == 0
        assert len(result.incidents) == 0
    
    def test_deduplicator_single_alert(self):
        """Test deduplicator with single alert"""
        alert = Alert(
            id="test-1",
            source="datadog",
            timestamp=datetime.now(),
            severity="critical",
            message="Test alert",
            tags={},
            metric_value=None
        )
        
        dedup = AlertDeduplicator()
        result = dedup.deduplicate([alert])
        
        assert result.total_alerts == 1
        assert result.unique_incidents == 1
        assert len(result.incidents) == 1
    
    def test_deduplicator_similar_alerts(self, sample_alerts):
        """Test deduplicator groups similar alerts"""
        # First two alerts are very similar (both about CPU on same host)
        dedup = AlertDeduplicator(similarity_threshold=0.7)
        result = dedup.deduplicate(sample_alerts)
        
        assert result.total_alerts == 4
        # Should have fewer incidents than alerts due to similarity
        assert result.unique_incidents < result.total_alerts
        assert result.deduplication_ratio > 1.0
    
    def test_deduplicator_confidence_scoring(self, sample_alerts):
        """Test confidence scoring for deduplicated alerts"""
        dedup = AlertDeduplicator()
        result = dedup.deduplicate(sample_alerts)
        
        for incident in result.incidents:
            assert 0 <= incident.confidence <= 100
    
    def test_deduplicate_function(self, sample_alerts):
        """Test convenience function"""
        result = deduplicate_alerts(sample_alerts, threshold=0.7)
        
        assert isinstance(result, DeduplicationResult)
        assert result.total_alerts == len(sample_alerts)


# Temporal Correlator Tests

class TestTemporalCorrelator:
    
    def test_correlator_initialization(self):
        """Test correlator can be initialized"""
        correlator = TemporalCorrelator(window_minutes=5)
        assert correlator.window_minutes == 5
    
    def test_correlator_empty_alerts(self, empty_alerts):
        """Test correlator handles empty alerts"""
        correlator = TemporalCorrelator()
        groups = correlator.correlate(empty_alerts)
        
        assert len(groups) == 0
    
    def test_correlator_single_alert(self):
        """Test correlator with single alert"""
        alert = Alert(
            id="test-1",
            source="datadog",
            timestamp=datetime.now(),
            severity="critical",
            message="Test",
            tags={},
            metric_value=None
        )
        
        correlator = TemporalCorrelator()
        groups = correlator.correlate([alert])
        
        assert len(groups) == 1
        assert len(groups[0]) == 1
    
    def test_correlator_time_window_grouping(self, sample_alerts):
        """Test alerts within time window are grouped"""
        correlator = TemporalCorrelator(window_minutes=5)
        groups = correlator.correlate(sample_alerts)
        
        # First two alerts are within 5 minutes
        assert len(groups) > 1  # Should have multiple groups
    
    def test_correlator_relationships(self, sample_alerts):
        """Test relationship identification"""
        correlator = TemporalCorrelator()
        incidents = correlator.correlate_with_relationships(sample_alerts)
        
        for incident_id, details in incidents.items():
            assert 'alert_count' in details
            assert 'relationships' in details
            assert 'affected_services' in details
    
    def test_correlate_function(self, sample_alerts):
        """Test convenience function"""
        incidents = correlate_alerts_by_time(sample_alerts, window_minutes=5)
        
        assert isinstance(incidents, dict)
        assert len(incidents) > 0


# RCA Engine Tests

class TestRCAEngine:
    
    def test_rca_initialization(self):
        """Test RCA engine can be initialized"""
        engine = RCAEngine()
        assert engine.patterns is not None
        assert len(engine.patterns) > 0
    
    def test_rca_empty_alerts(self, empty_alerts):
        """Test RCA handles empty alerts"""
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze(empty_alerts)
        
        assert root_cause == "Unknown"
        assert confidence == 0.0
        assert isinstance(actions, list)
    
    def test_rca_cpu_pattern_matching(self):
        """Test RCA matches CPU pattern"""
        alert = Alert(
            id="cpu-1",
            source="datadog",
            timestamp=datetime.now(),
            severity="critical",
            message="CPU usage > 90%",
            tags={"service": "api"},
            metric_value=95.0
        )
        
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze([alert])
        
        assert "CPU" in root_cause
        assert confidence > 0
        assert len(actions) > 0
    
    def test_rca_database_pattern(self):
        """Test RCA matches database pattern"""
        alert = Alert(
            id="db-1",
            source="splunk",
            timestamp=datetime.now(),
            severity="critical",
            message="PostgreSQL connection pool exhausted",
            tags={"service": "database"},
            metric_value=None
        )
        
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze([alert])
        
        assert "Database" in root_cause
        assert confidence > 0
    
    def test_rca_confidence_bounds(self, sample_alerts):
        """Test confidence is always 0-100"""
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze(sample_alerts)
        
        assert 0 <= confidence <= 100
    
    def test_rca_recommendations(self, sample_alerts):
        """Test RCA provides recommendations"""
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze(sample_alerts)
        
        assert isinstance(actions, list)
        # Should have at least some recommendations
        assert len(actions) > 0
    
    def test_analyze_function(self, sample_alerts):
        """Test convenience function"""
        root_cause, confidence, actions = analyze_incident(sample_alerts)
        
        assert isinstance(root_cause, str)
        assert 0 <= confidence <= 100
        assert isinstance(actions, list)


# Integration Tests

class TestIntegration:
    
    def test_full_pipeline(self, sample_alerts):
        """Test full dedup → temporal → RCA pipeline"""
        
        # Step 1: Deduplicate
        dedup_result = deduplicate_alerts(sample_alerts, threshold=0.7)
        assert dedup_result.total_alerts > 0
        
        # Step 2: Correlate by time
        temporal_groups = correlate_alerts_by_time(sample_alerts, window_minutes=5)
        assert len(temporal_groups) > 0
        
        # Step 3: Analyze for RCA
        root_cause, confidence, actions = analyze_incident(sample_alerts)
        assert root_cause != ""
        assert len(actions) > 0
    
    def test_incident_data_consistency(self, sample_alerts):
        """Test incident data is consistent"""
        result = deduplicate_alerts(sample_alerts)
        
        for incident in result.incidents:
            # Verify all incidents have required fields
            assert incident.incident_id
            assert incident.alert_count > 0
            assert len(incident.alert_ids) == incident.alert_count
            assert incident.first_alert_time is not None
            assert incident.last_alert_time is not None


# Edge Cases

class TestEdgeCases:
    
    def test_duplicate_alert_ids(self):
        """Test handling of duplicate alert IDs"""
        base_time = datetime.now()
        alerts = [
            Alert(
                id="same-id",
                source="datadog",
                timestamp=base_time,
                severity="critical",
                message="First message",
                tags={},
                metric_value=None
            ),
            Alert(
                id="same-id",
                source="datadog",
                timestamp=base_time + timedelta(seconds=10),
                severity="critical",
                message="Same message",
                tags={},
                metric_value=None
            ),
        ]
        
        result = deduplicate_alerts(alerts)
        # Should still process
        assert result.total_alerts == 2
    
    def test_special_characters_in_messages(self):
        """Test handling special characters"""
        alert = Alert(
            id="special-1",
            source="splunk",
            timestamp=datetime.now(),
            severity="warning",
            message="Error: [FATAL] Database connection ~timeout~ @failed#",
            tags={},
            metric_value=None
        )
        
        engine = RCAEngine()
        root_cause, confidence, actions = engine.analyze([alert])
        
        # Should not crash on special characters
        assert root_cause
    
    def test_very_long_message(self):
        """Test handling very long alert message"""
        long_message = "A" * 1000
        alert = Alert(
            id="long-1",
            source="datadog",
            timestamp=datetime.now(),
            severity="info",
            message=long_message,
            tags={},
            metric_value=None
        )
        
        dedup = AlertDeduplicator()
        result = dedup.deduplicate([alert])
        
        # Should handle without crashing
        assert result.total_alerts == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
