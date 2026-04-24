"""
Agent components — pure data structures.

In ECS, components are just data. No methods, no behavior.
All logic lives in systems (see systems.py).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from datetime import datetime


# ========== Identity Components ==========

@dataclass
class AgentSelf:
    """Root marker: identifies the top-level agent entity"""
    agent_id: str
    name: str
    version: str


@dataclass
class Identity:
    """Who the agent is and how it behaves"""
    role: str
    tone: str
    constraints: List[str] = field(default_factory=list)


# ========== Capability Components ==========

@dataclass
class Skill:
    """A tool or capability the agent can use"""
    skill_type: str          # e.g., "web_search", "code_execution"
    enabled: bool
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ControlStep:
    """One step in the agent's control flow"""
    name: str
    prompt: str
    order: int = 0           # for sequential ordering


# ========== Runtime State Components ==========

@dataclass
class ExecutionRecord:
    """One completed task execution"""
    timestamp: str
    task: str
    results: List[Dict[str, str]]  # step_name -> result
    success: bool
    satisfaction: Optional[int] = None
    notes: str = ""


@dataclass
class ExecutionHistory:
    """Component holding all past executions on this agent"""
    records: List[ExecutionRecord] = field(default_factory=list)


@dataclass
class TuningProposal:
    """Proposed changes generated during Tune Mode"""
    proposals: List[Dict[str, Any]] = field(default_factory=list)
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    accepted: Optional[bool] = None


@dataclass
class TuningHistory:
    """Log of all past tuning events"""
    entries: List[Dict[str, Any]] = field(default_factory=list)
