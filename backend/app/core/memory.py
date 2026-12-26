"""Cross-platform process memory diagnostics and low-memory runtime helpers (stdlib only)."""

from __future__ import annotations

import ctypes
import gc
import os
import sys

from app.core.logging import get_logger

logger = get_logger(__name__)


def apply_low_memory_env_defaults() -> None:
    """Keep BLAS/OpenMP/tokenizer thread pools single-threaded to avoid RAM spikes on small hosts."""
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


def get_memory_snapshot_mb() -> dict[str, float]:
    """Return current RSS and peak RSS in MiB safely on Linux (Render) and Windows."""
    rss_mb = 0.0
    peak_mb = 0.0
    try:
        if sys.platform.startswith("linux"):
            with open("/proc/self/status", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("VmRSS:"):
                        rss_mb = int(line.split()[1]) / 1024.0
                    elif line.startswith("VmHWM:"):
                        peak_mb = int(line.split()[1]) / 1024.0
        elif sys.platform == "win32":
            from ctypes import wintypes

            class _PMC(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi = ctypes.windll.psapi
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_PMC),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            pmc = _PMC()
            pmc.cb = ctypes.sizeof(pmc)
            if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                rss_mb = pmc.WorkingSetSize / (1024.0 * 1024.0)
                peak_mb = pmc.PeakWorkingSetSize / (1024.0 * 1024.0)
    except Exception:
        pass
    return {"rss_mb": round(rss_mb, 1), "peak_mb": round(peak_mb, 1)}


def release_unused_memory() -> None:
    """Trigger GC and ask glibc on Linux to return freed heap pages to the OS."""
    gc.collect()
    if sys.platform.startswith("linux"):
        try:
            libc = ctypes.CDLL("libc.so.6")
            libc.malloc_trim(0)
        except Exception:
            pass


def log_memory(stage: str) -> dict[str, float]:
    """Log current/peak RSS for a named lifecycle stage."""
    snap = get_memory_snapshot_mb()
    logger.info(
        "Memory [%s]: rss=%.1f MB peak=%.1f MB",
        stage,
        snap["rss_mb"],
        snap["peak_mb"],
    )
    return snap
