#!/usr/bin/env python3
"""
Startup script to run both FastAPI and gRPC servers.
"""

import asyncio
import multiprocessing
import os
import signal
import sys

def run_fastapi():
    """Run the FastAPI server."""
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=os.getenv("DEV_MODE", "false").lower() == "true",
        log_level="info"
    )

def run_grpc():
    """Run the gRPC server."""
    import grpc_server
    asyncio.run(grpc_server.serve())

def main():
    """Start both servers in separate processes."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║                                                              ║
    ║   🚀 TON Tutorial Generator                                  ║
    ║                                                              ║
    ║   Starting services...                                       ║
    ║                                                              ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Create processes
    fastapi_process = multiprocessing.Process(target=run_fastapi, name="fastapi")
    grpc_process = multiprocessing.Process(target=run_grpc, name="grpc")
    
    processes = [fastapi_process, grpc_process]
    
    def shutdown(signum, frame):
        print("\n🛑 Shutting down servers...")
        for p in processes:
            if p.is_alive():
                p.terminate()
                p.join(timeout=5)
        sys.exit(0)
    
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    
    # Start processes
    for p in processes:
        p.start()
    
    print("""
    ✅ Services running:
    
    📚 FastAPI + Swagger:  http://localhost:8000/docs
    📖 ReDoc:              http://localhost:8000/redoc
    🔌 gRPC:               localhost:50051
    
    Press Ctrl+C to stop.
    """)
    
    # Wait for processes
    try:
        for p in processes:
            p.join()
    except KeyboardInterrupt:
        shutdown(None, None)

if __name__ == "__main__":
    main()

