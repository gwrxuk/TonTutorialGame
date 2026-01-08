#!/usr/bin/env python3
"""
TON Tutorial Generator - gRPC Server
High-performance gRPC service for tutorial generation.
"""

import os
import asyncio
from concurrent import futures
from datetime import datetime
from pathlib import Path
from typing import List

import grpc
from grpc_reflection.v1alpha import reflection

# Import generated protobuf modules
import tutorial_pb2
import tutorial_pb2_grpc

from main import PlanParser, TutorialGenerator, TutorialTopic


class TutorialService(tutorial_pb2_grpc.TutorialServiceServicer):
    """gRPC service implementation for tutorial generation."""
    
    def __init__(self):
        self.plan_path = Path(os.getenv("PLAN_PATH", "/app/input/tonplan.txt"))
        self.output_dir = Path(os.getenv("OUTPUT_DIR", "/app/output"))
        self.topics: List[TutorialTopic] = []
        self.generated_cache = {}
        self._load_plan()
    
    def _load_plan(self):
        """Load the documentation plan."""
        if self.plan_path.exists():
            parser = PlanParser(str(self.plan_path))
            self.topics = parser.parse()
            print(f"Loaded {len(self.topics)} topics from plan")
    
    def _topic_to_proto(self, topic: TutorialTopic) -> tutorial_pb2.Topic:
        """Convert internal topic to protobuf message."""
        return tutorial_pb2.Topic(
            id=topic.id,
            title=topic.title,
            description=topic.description,
            category=topic.category,
            difficulty=topic.difficulty,
            tags=topic.tags,
            prerequisites=topic.prerequisites,
            estimated_time=topic.estimated_time
        )
    
    def ListTopics(self, request: tutorial_pb2.ListTopicsRequest, context) -> tutorial_pb2.ListTopicsResponse:
        """List all available topics with optional filtering."""
        topics = self.topics
        
        # Apply filters
        if request.category:
            topics = [t for t in topics if t.category == request.category]
        
        if request.difficulty:
            topics = [t for t in topics if t.difficulty == request.difficulty]
        
        if request.search_query:
            query = request.search_query.lower()
            topics = [t for t in topics if query in t.title.lower() or query in t.description.lower()]
        
        # Pagination
        total = len(topics)
        offset = request.offset if request.offset else 0
        limit = request.limit if request.limit else 50
        topics = topics[offset:offset + limit]
        
        return tutorial_pb2.ListTopicsResponse(
            topics=[self._topic_to_proto(t) for t in topics],
            total_count=total
        )
    
    def GetTopic(self, request: tutorial_pb2.GetTopicRequest, context) -> tutorial_pb2.Topic:
        """Get a specific topic by ID."""
        for topic in self.topics:
            if topic.id == request.topic_id:
                return self._topic_to_proto(topic)
        
        context.abort(grpc.StatusCode.NOT_FOUND, f"Topic {request.topic_id} not found")
    
    def GenerateTutorial(self, request: tutorial_pb2.GenerateTutorialRequest, context) -> tutorial_pb2.GenerateTutorialResponse:
        """Generate a tutorial for a specific topic."""
        # Find the topic
        topic = None
        for t in self.topics:
            if t.id == request.topic_id:
                topic = t
                break
        
        if not topic:
            context.abort(grpc.StatusCode.NOT_FOUND, f"Topic {request.topic_id} not found")
            return
        
        # Check cache
        if request.topic_id in self.generated_cache and not request.force_regenerate:
            cached = self.generated_cache[request.topic_id]
            return tutorial_pb2.GenerateTutorialResponse(
                topic_id=request.topic_id,
                title=topic.title,
                content=cached["content"],
                file_path=cached["path"],
                generated_at=cached["generated_at"],
                cached=True
            )
        
        # Generate
        generator = TutorialGenerator()
        generator.output_dir = self.output_dir
        
        tutorial = generator.generate(topic)
        file_path = generator.save(tutorial)
        
        # Cache the result
        self.generated_cache[request.topic_id] = {
            "content": tutorial.content,
            "path": str(file_path),
            "generated_at": tutorial.generated_at
        }
        
        return tutorial_pb2.GenerateTutorialResponse(
            topic_id=request.topic_id,
            title=topic.title,
            content=tutorial.content,
            file_path=str(file_path),
            generated_at=tutorial.generated_at,
            cached=False
        )
    
    def GenerateBatch(self, request: tutorial_pb2.GenerateBatchRequest, context):
        """Stream tutorial generation for multiple topics."""
        topics_to_generate = self.topics
        
        # Filter by IDs if provided
        if request.topic_ids:
            topics_to_generate = [t for t in topics_to_generate if t.id in request.topic_ids]
        
        # Filter by category
        if request.categories:
            topics_to_generate = [t for t in topics_to_generate if t.category in request.categories]
        
        # Filter by difficulty
        if request.difficulties:
            topics_to_generate = [t for t in topics_to_generate if t.difficulty in request.difficulties]
        
        generator = TutorialGenerator()
        generator.output_dir = self.output_dir
        
        total = len(topics_to_generate)
        
        for idx, topic in enumerate(topics_to_generate):
            try:
                tutorial = generator.generate(topic)
                file_path = generator.save(tutorial)
                
                self.generated_cache[topic.id] = {
                    "content": tutorial.content,
                    "path": str(file_path),
                    "generated_at": tutorial.generated_at
                }
                
                yield tutorial_pb2.GenerateBatchResponse(
                    topic_id=topic.id,
                    title=topic.title,
                    status="success",
                    file_path=str(file_path),
                    progress=idx + 1,
                    total=total
                )
            except Exception as e:
                yield tutorial_pb2.GenerateBatchResponse(
                    topic_id=topic.id,
                    title=topic.title,
                    status="error",
                    error_message=str(e),
                    progress=idx + 1,
                    total=total
                )
    
    def GetStats(self, request: tutorial_pb2.Empty, context) -> tutorial_pb2.StatsResponse:
        """Get generation statistics."""
        by_category = {}
        by_difficulty = {}
        
        for topic in self.topics:
            by_category[topic.category] = by_category.get(topic.category, 0) + 1
            by_difficulty[topic.difficulty] = by_difficulty.get(topic.difficulty, 0) + 1
        
        return tutorial_pb2.StatsResponse(
            total_topics=len(self.topics),
            total_generated=len(self.generated_cache),
            by_category=by_category,
            by_difficulty=by_difficulty
        )
    
    def HealthCheck(self, request: tutorial_pb2.Empty, context) -> tutorial_pb2.HealthResponse:
        """Health check endpoint."""
        return tutorial_pb2.HealthResponse(
            status="healthy",
            version="1.0.0",
            timestamp=datetime.now().isoformat()
        )


async def serve():
    """Start the gRPC server."""
    server = grpc.aio.server(futures.ThreadPoolExecutor(max_workers=10))
    
    # Add service
    tutorial_pb2_grpc.add_TutorialServiceServicer_to_server(
        TutorialService(), server
    )
    
    # Enable reflection for debugging
    SERVICE_NAMES = (
        tutorial_pb2.DESCRIPTOR.services_by_name['TutorialService'].full_name,
        reflection.SERVICE_NAME,
    )
    reflection.enable_server_reflection(SERVICE_NAMES, server)
    
    # Start server
    port = os.getenv("GRPC_PORT", "50051")
    server.add_insecure_port(f'[::]:{port}')
    
    print(f"🚀 gRPC server starting on port {port}...")
    await server.start()
    
    print(f"✅ gRPC server running at 0.0.0.0:{port}")
    print(f"   Reflection enabled for grpcurl/grpcui")
    
    await server.wait_for_termination()


if __name__ == "__main__":
    asyncio.run(serve())

