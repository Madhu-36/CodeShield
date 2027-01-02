import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from src.enterprise.draco_dlp.service import DracoDLPService
from src.enterprise.entropy_warden.service import EntropyWardenService
from src.enterprise.glyph_sanitizer.service import GlyphSanitizerService
from src.enterprise.spectre_scanner.service import SpectreScannerService
from src.slicer.ast_parser import CodeSlicer


class _FallbackLocalStore:
    """Pure-Python file-backed fallback index used when ChromaDB gRPC DLLs are unavailable."""

    def __init__(self, persist_directory: str) -> None:
        self._store_path = Path(persist_directory) / "local_slices.json"
        self._records: Dict[str, Dict[str, object]] = {}
        if self._store_path.exists():
            try:
                self._records = json.loads(self._store_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._records = {}

    def count(self) -> int:
        return len(self._records)

    def upsert(
        self,
        documents: List[str],
        metadatas: Optional[List[dict]] = None,
        ids: Optional[List[str]] = None,
    ) -> None:
        meta_list = metadatas if metadatas is not None else [{} for _ in documents]
        id_list = ids if ids is not None else [str(i) for i in range(len(documents))]
        for doc, meta, doc_id in zip(documents, meta_list, id_list):
            self._records[doc_id] = {"document": doc, "metadata": meta}
        self._store_path.parent.mkdir(parents=True, exist_ok=True)
        self._store_path.write_text(json.dumps(self._records, indent=2), encoding="utf-8")

    def query(self, query_texts: List[str], n_results: int = 3) -> Dict[str, List[List[str]]]:
        if not query_texts or not self._records:
            return {"documents": [[]]}
        query_terms = set(re.findall(r"[A-Za-z0-9_]+", query_texts[0].lower()))
        scored: List[Tuple[int, str]] = []
        for entry in self._records.values():
            doc = str(entry.get("document", ""))
            doc_terms = set(re.findall(r"[A-Za-z0-9_]+", doc.lower()))
            overlap = len(query_terms & doc_terms)
            scored.append((overlap, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        top_docs = [doc for _, doc in scored[:n_results]]
        return {"documents": [top_docs]}


class LocalRepositoryRAG:
    """
    Lightweight local vector/keyword index over AST structure and project context.
    Filters prompt-injection slices via Spectre + Glyph and scrubs credentials via
    Draco DLP + Entropy Warden before indexing.
    """

    def __init__(self, persist_directory: str = "./.CodeShield_chroma"):
        self.persist_directory = persist_directory
        self.slicer = CodeSlicer()
        self.glyph = GlyphSanitizerService()
        self.spectre = SpectreScannerService()
        self.dlp = DracoDLPService()
        self.entropy = EntropyWardenService()
        self.last_skipped_malicious = 0
        self.backend = "chromadb"
        try:
            import chromadb  # Lazy import avoids DLL/optional-dep errors when unused

            self.client = chromadb.PersistentClient(path=persist_directory)
            self.collection = self.client.get_or_create_collection(name="codebase_slices")
        except (ImportError, OSError):
            self.client = None
            self.collection = _FallbackLocalStore(persist_directory)
            self.backend = "local_fallback"

    def sanitize_and_filter_slice(self, code_content: str) -> Optional[str]:
        """
        Screen a candidate AST slice for hidden Unicode and injection signatures,
        then scrub secret credentials cleanly before vector persistence.
        """
        glyph_report = self.glyph.scan_text(code_content or "")
        cleaned = glyph_report.sanitized_text
        spectre_report = self.spectre.scan_source(cleaned)
        if not spectre_report.safe_for_ingestion:
            return None

        dlp_res = self.dlp.scan_and_redact(cleaned)
        entropy_res = self.entropy.scan_and_redact(dlp_res.redacted_text)
        return entropy_res.redacted_text

    def index_slice(self, slice_id: str, code_content: str, metadata: Optional[dict] = None) -> bool:
        """
        Screen and index a specific method/class slice; returns False if rejected as unsafe.
        """
        safe_content = self.sanitize_and_filter_slice(code_content)
        if safe_content is None:
            self.last_skipped_malicious += 1
            return False
        upsert_kwargs: Dict[str, object] = {
            "documents": [safe_content],
            "ids": [slice_id],
        }
        if metadata:
            upsert_kwargs["metadatas"] = [metadata]
        self.collection.upsert(**upsert_kwargs)
        return True

    def retrieve_context(self, query: str, n_results: int = 3) -> List[str]:
        """
        Retrieve relevant codebase slices for a given natural language query.
        """
        if self.collection.count() == 0:
            return []

        results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, self.collection.count()),
        )
        return results["documents"][0] if results and "documents" in results and results["documents"] else []

    def index_directory(self, root_dir: str) -> int:
        """
        Walk through a directory, parse Python files, extract function/class slices,
        sanitize and filter them, and index safe slices locally.
        """
        root_path = Path(root_dir)
        self.last_skipped_malicious = 0
        count = 0
        excluded_parts = {".venv", "venv", "__pycache__", ".git", ".pytest_cache"}
        for py_file in root_path.rglob("*.py"):
            if excluded_parts & set(py_file.parts):
                continue

            try:
                with open(py_file, "r", encoding="utf-8") as f:
                    source_code = f.read()
            except Exception:
                continue

            lines = source_code.splitlines()
            seen_slices = set()

            for line_idx in range(0, len(lines), 10):
                slice_content = self.slicer.get_slice_for_line(source_code, line_idx + 1)

                if slice_content and slice_content not in seen_slices and len(slice_content) > 10:
                    seen_slices.add(slice_content)
                    slice_id = f"{py_file.relative_to(root_path)}:{line_idx + 1}"

                    if self.index_slice(
                        slice_id=slice_id,
                        code_content=slice_content,
                        metadata={"file": str(py_file), "line": line_idx + 1},
                    ):
                        count += 1

        return count
