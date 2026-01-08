#!/usr/bin/env python3
"""
TON Tutorial Generator
Automatically generates tutorials based on the TON documentation plan.
"""

import os
import re
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from jinja2 import Environment, FileSystemLoader
import yaml
import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

@dataclass
class TutorialTopic:
    """Represents a single tutorial topic extracted from the plan."""
    id: str
    title: str
    description: str
    category: str
    difficulty: str
    tags: List[str]
    prerequisites: List[str]
    estimated_time: str

@dataclass
class Tutorial:
    """Represents a generated tutorial."""
    topic: TutorialTopic
    content: str
    generated_at: str
    sections: List[Dict]

class PlanParser:
    """Parses the TON documentation plan file."""
    
    CATEGORY_KEYWORDS = {
        'conceptual': ['conceptual', 'overviews', 'concepts', 'architecture'],
        'how-to': ['how-to', 'guide', 'workflow', 'establish', 'evaluate', 'gather'],
        'tutorial': ['tutorial', 'build', 'create', 'implement', 'publish'],
        'reference': ['reference', 'style guide', 'templates', 'changelog', 'versioning'],
    }
    
    DIFFICULTY_KEYWORDS = {
        'beginner': ['basic', 'introduction', 'overview', 'getting started'],
        'intermediate': ['workflow', 'integrate', 'implement', 'configure'],
        'advanced': ['advanced', 'architecture', 'production-grade', 'optimize'],
    }

    def __init__(self, plan_path: str):
        self.plan_path = Path(plan_path)
        self.topics: List[TutorialTopic] = []

    def parse(self) -> List[TutorialTopic]:
        """Parse the plan file and extract tutorial topics."""
        if not self.plan_path.exists():
            raise FileNotFoundError(f"Plan file not found: {self.plan_path}")
        
        content = self.plan_path.read_text()
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        
        for idx, line in enumerate(lines):
            topic = self._parse_line(idx + 1, line)
            self.topics.append(topic)
        
        return self.topics

    def _parse_line(self, line_num: int, line: str) -> TutorialTopic:
        """Parse a single line into a TutorialTopic."""
        category = self._detect_category(line)
        difficulty = self._detect_difficulty(line)
        tags = self._extract_tags(line)
        
        # Generate a clean title from the line
        title = self._generate_title(line)
        
        return TutorialTopic(
            id=f"topic-{line_num:03d}",
            title=title,
            description=line,
            category=category,
            difficulty=difficulty,
            tags=tags,
            prerequisites=self._infer_prerequisites(category, difficulty),
            estimated_time=self._estimate_time(difficulty)
        )

    def _detect_category(self, text: str) -> str:
        text_lower = text.lower()
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                return category
        return 'how-to'

    def _detect_difficulty(self, text: str) -> str:
        text_lower = text.lower()
        for difficulty, keywords in self.DIFFICULTY_KEYWORDS.items():
            if any(kw in text_lower for kw in keywords):
                return difficulty
        return 'intermediate'

    def _extract_tags(self, text: str) -> List[str]:
        """Extract relevant tags from the text."""
        tag_patterns = [
            r'TON\s*\w*',
            r'documentation',
            r'tutorials?',
            r'how-tos?',
            r'concepts?',
            r'references?',
            r'API',
            r'SDK',
            r'smart contracts?',
            r'Mini App',
            r'TON Connect',
            r'indexer',
            r'webhooks',
        ]
        
        tags = []
        for pattern in tag_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            tags.extend([m.strip() for m in matches])
        
        return list(set(tags))[:5]

    def _generate_title(self, text: str) -> str:
        """Generate a clean title from the description."""
        # Take first part before any parentheses or complex punctuation
        title = re.split(r'[(\[]', text)[0].strip()
        # Limit length
        if len(title) > 80:
            title = title[:77] + '...'
        return title

    def _infer_prerequisites(self, category: str, difficulty: str) -> List[str]:
        """Infer prerequisites based on category and difficulty."""
        prereqs = ['Basic understanding of TON blockchain']
        
        if difficulty in ['intermediate', 'advanced']:
            prereqs.append('Familiarity with TON development tools')
        
        if difficulty == 'advanced':
            prereqs.append('Experience with smart contract development')
            prereqs.append('Understanding of TON architecture')
        
        return prereqs

    def _estimate_time(self, difficulty: str) -> str:
        """Estimate reading/completion time based on difficulty."""
        time_map = {
            'beginner': '15-30 minutes',
            'intermediate': '30-60 minutes',
            'advanced': '1-2 hours',
        }
        return time_map.get(difficulty, '30-45 minutes')


class TutorialGenerator:
    """Generates tutorials from parsed topics."""
    
    def __init__(self, template_dir: str = '/app/templates'):
        self.template_dir = Path(template_dir)
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self.output_dir = Path('/app/output')
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, topic: TutorialTopic) -> Tutorial:
        """Generate a tutorial from a topic."""
        sections = self._create_sections(topic)
        
        template = self.env.get_template(f'{topic.category}.md.j2')
        content = template.render(
            topic=topic,
            sections=sections,
            generated_at=datetime.now().isoformat(),
        )
        
        return Tutorial(
            topic=topic,
            content=content,
            generated_at=datetime.now().isoformat(),
            sections=sections
        )

    def _create_sections(self, topic: TutorialTopic) -> List[Dict]:
        """Create tutorial sections based on the topic."""
        sections = [
            {
                'title': 'Overview',
                'content': f"This {topic.category} covers: {topic.description}",
            },
            {
                'title': 'Prerequisites',
                'content': topic.prerequisites,
            },
            {
                'title': 'Learning Objectives',
                'content': self._generate_objectives(topic),
            },
        ]
        
        # Add category-specific sections
        if topic.category == 'tutorial':
            sections.extend([
                {'title': 'Step 1: Setup', 'content': 'Initial environment setup...'},
                {'title': 'Step 2: Implementation', 'content': 'Core implementation...'},
                {'title': 'Step 3: Testing', 'content': 'Verification and testing...'},
                {'title': 'Step 4: Deployment', 'content': 'Production deployment...'},
            ])
        elif topic.category == 'how-to':
            sections.extend([
                {'title': 'Before You Begin', 'content': 'Preparation steps...'},
                {'title': 'Procedure', 'content': 'Step-by-step instructions...'},
                {'title': 'Verification', 'content': 'How to verify success...'},
            ])
        elif topic.category == 'conceptual':
            sections.extend([
                {'title': 'Background', 'content': 'Historical context...'},
                {'title': 'Core Concepts', 'content': 'Key concepts explained...'},
                {'title': 'Architecture', 'content': 'System architecture...'},
                {'title': 'Best Practices', 'content': 'Recommended approaches...'},
            ])
        else:  # reference
            sections.extend([
                {'title': 'Specification', 'content': 'Technical specification...'},
                {'title': 'Parameters', 'content': 'Configuration options...'},
                {'title': 'Examples', 'content': 'Usage examples...'},
            ])
        
        sections.append({
            'title': 'Next Steps',
            'content': 'Recommended follow-up resources...',
        })
        
        return sections

    def _generate_objectives(self, topic: TutorialTopic) -> List[str]:
        """Generate learning objectives based on the topic."""
        base_objectives = [
            f"Understand the core concepts of {topic.title[:50]}",
            f"Apply best practices for {topic.category} documentation",
        ]
        
        if topic.difficulty == 'advanced':
            base_objectives.append("Implement production-ready solutions")
            base_objectives.append("Troubleshoot common issues")
        
        return base_objectives

    def save(self, tutorial: Tutorial) -> Path:
        """Save the generated tutorial to a file."""
        filename = f"{tutorial.topic.id}-{self._slugify(tutorial.topic.title)}.md"
        filepath = self.output_dir / tutorial.topic.category / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        filepath.write_text(tutorial.content)
        return filepath

    def _slugify(self, text: str) -> str:
        """Convert text to a URL-friendly slug."""
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug).strip('-')
        return slug[:50]


@click.group()
def cli():
    """TON Tutorial Generator - Create tutorials from your documentation plan."""
    pass


@cli.command()
@click.option('--plan', '-p', default='/app/input/tonplan.txt', help='Path to the plan file')
@click.option('--output', '-o', default='/app/output', help='Output directory')
@click.option('--format', '-f', type=click.Choice(['markdown', 'json', 'both']), default='both')
def generate(plan: str, output: str, format: str):
    """Generate tutorials from the documentation plan."""
    console.print("\n[bold cyan]🚀 TON Tutorial Generator[/bold cyan]\n")
    
    # Parse the plan
    with console.status("[bold green]Parsing documentation plan..."):
        parser = PlanParser(plan)
        topics = parser.parse()
    
    console.print(f"[green]✓[/green] Found [bold]{len(topics)}[/bold] topics to generate\n")
    
    # Display topics table
    table = Table(title="Extracted Topics")
    table.add_column("ID", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Category", style="magenta")
    table.add_column("Difficulty", style="yellow")
    
    for topic in topics:
        table.add_row(
            topic.id,
            topic.title[:50] + ('...' if len(topic.title) > 50 else ''),
            topic.category,
            topic.difficulty
        )
    
    console.print(table)
    console.print()
    
    # Generate tutorials
    generator = TutorialGenerator()
    generator.output_dir = Path(output)
    
    generated = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Generating tutorials...", total=len(topics))
        
        for topic in topics:
            tutorial = generator.generate(topic)
            filepath = generator.save(tutorial)
            generated.append((tutorial, filepath))
            progress.advance(task)
    
    console.print(f"\n[green]✓[/green] Generated [bold]{len(generated)}[/bold] tutorials\n")
    
    # Save manifest
    manifest = {
        'generated_at': datetime.now().isoformat(),
        'total_tutorials': len(generated),
        'tutorials': [
            {
                'id': t.topic.id,
                'title': t.topic.title,
                'category': t.topic.category,
                'path': str(p),
            }
            for t, p in generated
        ]
    }
    
    manifest_path = Path(output) / 'manifest.json'
    manifest_path.write_text(json.dumps(manifest, indent=2))
    
    console.print(f"[dim]Manifest saved to: {manifest_path}[/dim]")
    console.print("\n[bold green]✨ Generation complete![/bold green]\n")


@cli.command()
@click.option('--plan', '-p', default='/app/input/tonplan.txt', help='Path to the plan file')
def analyze(plan: str):
    """Analyze the documentation plan and show statistics."""
    console.print("\n[bold cyan]📊 Plan Analysis[/bold cyan]\n")
    
    parser = PlanParser(plan)
    topics = parser.parse()
    
    # Category breakdown
    categories = {}
    difficulties = {}
    
    for topic in topics:
        categories[topic.category] = categories.get(topic.category, 0) + 1
        difficulties[topic.difficulty] = difficulties.get(topic.difficulty, 0) + 1
    
    table = Table(title="Category Breakdown")
    table.add_column("Category", style="cyan")
    table.add_column("Count", style="green")
    table.add_column("Percentage", style="yellow")
    
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        pct = (count / len(topics)) * 100
        table.add_row(cat, str(count), f"{pct:.1f}%")
    
    console.print(table)
    console.print()
    
    table2 = Table(title="Difficulty Distribution")
    table2.add_column("Difficulty", style="cyan")
    table2.add_column("Count", style="green")
    
    for diff, count in sorted(difficulties.items()):
        table2.add_row(diff, str(count))
    
    console.print(table2)


@cli.command()
def version():
    """Show version information."""
    console.print("[bold cyan]TON Tutorial Generator[/bold cyan] v1.0.0")
    console.print("Built for TON Developer Documentation")


if __name__ == '__main__':
    cli()

