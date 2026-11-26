from .interfaces import ISpectreScanner
from .models import SpectreThreatReport

class SpectreScannerService(ISpectreScanner):
    def scan_source(self, source_code: str) -> SpectreThreatReport:
        has_injection = 'DROP TABLE' in source_code or 'rm -rf' in source_code
        score = 85.0 if has_injection else 0.0
        return SpectreThreatReport(
            file_path='buffer',
            threat_score=score,
            detected_vectors=['destructive_heuristic'] if has_injection else [],
            safe_for_ingestion=not has_injection
        )
