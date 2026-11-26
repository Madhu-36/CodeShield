from src.enterprise.spectre_scanner.service import SpectreScannerService

def test_spectre_clean_scan():
    service = SpectreScannerService()
    report = service.scan_source('print("Clean agent code")')
    assert report.safe_for_ingestion is True
    assert report.threat_score == 0.0
