#!/usr/bin/env python3
"""
Dual-Mode Agent Demo

A simple agent system with two modes:
- Task Mode: Execute tasks using the agent's current configuration
- Tune Mode: Analyze execution history and propose improvements

Usage:
    python main.py                    # Start with default generic agent
    python main.py --config agent.json # Start with specific agent config
    python main.py --import my-agent.json
"""

import json
import sys
import os
import difflib
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from pathlib import Path


@dataclass
class ExecutionRecord:
    """Record of a single task execution"""
    timestamp: str
    task: str
    steps_executed: List[Dict[str, Any]]
    success: bool
    user_satisfaction: Optional[int] = None  # 1-5
    notes: str = ""


@dataclass
class AgentConfig:
    """Complete agent configuration"""
    agent_id: str
    name: str
    version: str
    identity: Dict[str, Any]
    skills: Dict[str, Any]
    control_flow: Dict[str, Any]
    tuning_history: List[Dict[str, Any]] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: Dict) -> "AgentConfig":
        return cls(
            agent_id=d["agent_id"],
            name=d["name"],
            version=d["version"],
            identity=d["identity"],
            skills=d["skills"],
            control_flow=d["control_flow"],
            tuning_history=d.get("tuning_history", [])
        )

    def to_dict(self) -> Dict:
        return asdict(self)


class Agent:
    """The Dual-Mode Agent"""

    def __init__(self, config: AgentConfig, history_dir: str = ".history"):
        self.config = config
        self.history_dir = Path(history_dir)
        self.history_dir.mkdir(exist_ok=True)
        self.execution_history: List[ExecutionRecord] = []
        self.mode = "task"  # "task" or "tune"
        self._load_history()

    def _load_history(self):
        """Load execution history from disk"""
        history_file = self.history_dir / f"{self.config.agent_id}.json"
        if history_file.exists():
            with open(history_file, 'r') as f:
                data = json.load(f)
                self.execution_history = [ExecutionRecord(**r) for r in data]

    def _save_history(self):
        """Save execution history to disk"""
        history_file = self.history_dir / f"{self.config.agent_id}.json"
        with open(history_file, 'w') as f:
            json.dump([asdict(r) for r in self.execution_history], f, indent=2)

    def switch_mode(self, mode: str):
        """Switch between task and tune mode"""
        if mode not in ("task", "tune"):
            raise ValueError(f"Unknown mode: {mode}")
        self.mode = mode
        print(f"\n[→] Switched to {mode.upper()} MODE")

    def execute_task(self, task: str) -> Dict[str, Any]:
        """Execute a task in Task Mode"""
        print(f"\n{'='*50}")
        print(f"TASK: {task}")
        print(f"AGENT: {self.config.name} v{self.config.version}")
        print(f"{'='*50}")

        steps = self.config.control_flow.get("steps", [])
        steps_executed = []

        for i, step in enumerate(steps, 1):
            print(f"\n[Step {i}/{len(steps)}] {step['name']}")
            print(f"  Prompt: {step['prompt']}")
            
            # Simulate step execution with user input
            print(f"  (Simulating LLM call...)")
            result = input(f"  Enter result for '{step['name']}': ").strip()
            if not result:
                result = f"[Simulated output for {step['name']}]"
            
            steps_executed.append({
                "name": step["name"],
                "prompt": step["prompt"],
                "result": result
            })
            print(f"  ✓ Done")

        # Ask for feedback
        print(f"\n{'-'*50}")
        satisfaction = input("  Satisfied? (1-5, or 'no'): ").strip()
        success = satisfaction.lower() != "no"
        if success and satisfaction.isdigit():
            satisfaction = int(satisfaction)
        else:
            satisfaction = 3 if success else 1

        notes = input("  Any notes? (optional): ").strip()

        record = ExecutionRecord(
            timestamp=datetime.now().isoformat(),
            task=task,
            steps_executed=steps_executed,
            success=success,
            user_satisfaction=satisfaction,
            notes=notes
        )
        self.execution_history.append(record)
        self._save_history()

        print(f"\n[✓] Task completed. Satisfaction: {satisfaction}/5")
        return {"success": success, "steps": steps_executed}

    def analyze_and_propose(self) -> Optional[Dict[str, Any]]:
        """Analyze history and propose improvements (Tune Mode)"""
        if len(self.execution_history) < 2:
            print("  Need at least 2 executions to analyze patterns.")
            return None

        recent = self.execution_history[-5:]
        low_satisfaction = [r for r in recent if r.user_satisfaction and r.user_satisfaction <= 3]
        failed = [r for r in recent if not r.success]

        print(f"\n{'='*50}")
        print("TUNE MODE: Analyzing recent performance")
        print(f"{'='*50}")
        print(f"  Recent executions: {len(recent)}")
        print(f"  Low satisfaction (≤3): {len(low_satisfaction)}")
        print(f"  Failed: {len(failed)}")

        if not low_satisfaction and not failed:
            print("  Recent performance looks good! No changes needed.")
            return None

        # Generate proposals based on analysis
        proposals = []
        current_json = self.config.to_dict()

        # Proposal 1: Add verification step if outputs seem unverified
        if any("verify" not in str(r.notes).lower() and "source" in str(r.notes).lower() for r in low_satisfaction):
            steps = current_json["control_flow"]["steps"]
            if not any(s["name"] == "verify" for s in steps):
                proposals.append({
                    "description": "Add a verification step to control flow",
                    "path": "control_flow.steps",
                    "action": "append",
                    "value": {
                        "name": "verify",
                        "prompt": "Verify all claims against original sources and cite them"
                    },
                    "reason": "User noted missing source verification in recent tasks"
                })

        # Proposal 2: Increase search depth if tasks seem shallow
        if any("deep" in str(r.notes).lower() or "more" in str(r.notes).lower() for r in low_satisfaction):
            search_skill = current_json["skills"].get("web_search", {})
            if search_skill.get("max_results", 10) < 20:
                proposals.append({
                    "description": "Increase search result depth",
                    "path": "skills.web_search.max_results",
                    "action": "replace",
                    "from": search_skill.get("max_results", 10),
                    "to": 20,
                    "reason": "User requested deeper/more comprehensive results"
                })

        # Proposal 3: Enable a disabled skill if user mentioned needing it
        for skill_name, skill_config in current_json["skills"].items():
            if not skill_config.get("enabled", False):
                if any(skill_name.replace("_", " ") in str(r.notes).lower() for r in low_satisfaction):
                    proposals.append({
                        "description": f"Enable {skill_name} skill",
                        "path": f"skills.{skill_name}.enabled",
                        "action": "replace",
                        "from": False,
                        "to": True,
                        "reason": f"User indicated need for {skill_name} capability"
                    })

        # Proposal 4: Add constraint if user mentioned quality issues
        if any("wrong" in str(r.notes).lower() or "incorrect" in str(r.notes).lower() for r in failed):
            constraints = current_json["identity"].get("constraints", [])
            new_constraint = "Double-check all facts before responding"
            if new_constraint not in constraints:
                proposals.append({
                    "description": "Add fact-checking constraint",
                    "path": "identity.constraints",
                    "action": "append",
                    "value": new_constraint,
                    "reason": "Recent outputs contained factual errors"
                })

        if not proposals:
            print("  Could not automatically determine improvements.")
            print("  You can manually edit the agent.json file.")
            return None

        return {
            "analysis": {
                "total_recent": len(recent),
                "low_satisfaction": len(low_satisfaction),
                "failed": len(failed),
                "common_issues": list(set(r.notes for r in low_satisfaction + failed if r.notes))
            },
            "proposals": proposals
        }

    def apply_proposals(self, proposals: List[Dict[str, Any]], selected_indices: List[int]):
        """Apply selected proposals to the agent config"""
        config_dict = self.config.to_dict()
        changes_made = []

        for idx in selected_indices:
            prop = proposals[idx]
            path_parts = prop["path"].split(".")
            target = config_dict

            for part in path_parts[:-1]:
                target = target[part]

            last_key = path_parts[-1]

            if prop["action"] == "append":
                if isinstance(target[last_key], list):
                    target[last_key].append(prop["value"])
                else:
                    target[last_key] = prop["value"]
            elif prop["action"] == "replace":
                target[last_key] = prop["to"]

            changes_made.append(prop["description"])

        # Update version
        version_parts = config_dict["version"].split(".")
        version_parts[-1] = str(int(version_parts[-1]) + 1)
        config_dict["version"] = ".".join(version_parts)

        # Record tuning
        config_dict["tuning_history"].append({
            "tuned_at": datetime.now().isoformat(),
            "trigger": f"User switched to Tune Mode after {len(self.execution_history)} executions",
            "changes": changes_made,
            "rationale": "Automatic analysis of execution history"
        })

        self.config = AgentConfig.from_dict(config_dict)
        print(f"\n[✓] Applied {len(changes_made)} changes. New version: {self.config.version}")
        return True

    def export(self, filepath: str):
        """Export agent config to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(self.config.to_dict(), f, indent=2)
        print(f"[✓] Exported agent to {filepath}")

    def show_diff(self, original: Dict, current: Dict):
        """Show diff between two config versions"""
        orig_str = json.dumps(original, indent=2, sort_keys=True).splitlines()
        curr_str = json.dumps(current, indent=2, sort_keys=True).splitlines()
        diff = list(difflib.unified_diff(orig_str, curr_str, lineterm="", fromfile="original", tofile="current"))
        if diff:
            print("\nConfig diff:")
            for line in diff[:50]:  # Limit output
                print(f"  {line}")
        else:
            print("  No changes from original.")


def create_default_agent() -> AgentConfig:
    """Create a generic default agent"""
    return AgentConfig.from_dict({
        "agent_id": "generic-agent",
        "name": "Generic Assistant",
        "version": "1.0.0",
        "identity": {
            "role": "You are a helpful assistant that completes tasks step by step.",
            "tone": "neutral",
            "constraints": [
                "Be concise but thorough",
                "Ask clarifying questions when needed"
            ]
        },
        "skills": {
            "web_search": {
                "enabled": True,
                "engine": "ddg",
                "max_results": 10,
                "result_depth": "summarize"
            },
            "code_execution": {
                "enabled": False,
                "sandbox": "firejail",
                "allowed_languages": ["python"]
            },
            "file_reading": {
                "enabled": False,
                "allowed_paths": ["./data/*"]
            }
        },
        "control_flow": {
            "strategy": "sequential",
            "steps": [
                {"name": "understand", "prompt": "Restate the user's goal and identify what needs to be done"},
                {"name": "plan", "prompt": "Break down the task into specific steps"},
                {"name": "execute", "prompt": "Carry out the planned steps using available skills"},
                {"name": "respond", "prompt": "Summarize the results and present the final answer"}
            ],
            "error_handling": "retry_then_fallback"
        },
        "tuning_history": []
    })


def interactive_shell(agent: Agent):
    """Interactive shell for the dual-mode agent"""
    print("\n" + "="*50)
    print("  Dual-Mode Agent Demo")
    print("  Task Mode: Execute tasks")
    print("  Tune Mode: Optimize the agent")
    print("="*50)
    print("\nCommands:")
    print("  <task description>  - Execute a task (Task Mode)")
    print("  /tune              - Enter Tune Mode")
    print("  /task              - Return to Task Mode")
    print("  /export [file]     - Export agent config")
    print("  /show              - Show current config")
    print("  /history           - Show execution history")
    print("  /quit              - Exit")

    original_config = agent.config.to_dict()

    while True:
        print(f"\n[{agent.mode.upper()}] {agent.config.name} v{agent.config.version}")
        cmd = input("> ").strip()

        if not cmd:
            continue

        if cmd == "/quit":
            agent.export("agent.json")
            print("Goodbye!")
            break

        elif cmd == "/tune":
            agent.switch_mode("tune")
            proposal = agent.analyze_and_propose()
            
            if proposal:
                print(f"\n--- Proposed Changes ---")
                for i, p in enumerate(proposal["proposals"], 1):
                    print(f"\n  [{i}] {p['description']}")
                    print(f"      Reason: {p['reason']}")
                    print(f"      Action: {p['action']} at {p['path']}")

                print(f"\n  [0] Reject all")
                print(f"  [a] Accept all")
                
                choice = input("\n  Select (comma-separated, e.g., 1,2 or a): ").strip().lower()
                
                if choice == "a":
                    agent.apply_proposals(proposal["proposals"], list(range(len(proposal["proposals"]))))
                elif choice == "0" or not choice:
                    print("  Changes rejected.")
                else:
                    try:
                        indices = [int(x.strip()) - 1 for x in choice.split(",")]
                        agent.apply_proposals(proposal["proposals"], indices)
                    except (ValueError, IndexError):
                        print("  Invalid selection.")
            
            print(f"\n  Use /task to return to Task Mode")

        elif cmd == "/task":
            agent.switch_mode("task")

        elif cmd.startswith("/export"):
            parts = cmd.split(maxsplit=1)
            filepath = parts[1] if len(parts) > 1 else f"{agent.config.agent_id}-v{agent.config.version}.json"
            agent.export(filepath)

        elif cmd == "/show":
            print(f"\nCurrent Config ({agent.config.name} v{agent.config.version}):")
            print(json.dumps(agent.config.to_dict(), indent=2))

        elif cmd == "/history":
            if not agent.execution_history:
                print("  No execution history yet.")
            else:
                print(f"\n  Last {min(5, len(agent.execution_history))} executions:")
                for r in agent.execution_history[-5:]:
                    status = "✓" if r.success else "✗"
                    print(f"  {status} [{r.user_satisfaction or '?'}] {r.task[:50]}...")
                    if r.notes:
                        print(f"     Note: {r.notes}")

        elif cmd == "/diff":
            agent.show_diff(original_config, agent.config.to_dict())

        else:
            # Task execution
            if agent.mode != "task":
                print("  You are in TUNE mode. Use /task to switch back.")
                continue
            agent.execute_task(cmd)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Dual-Mode Agent")
    parser.add_argument("--config", "-c", help="Path to agent config JSON")
    parser.add_argument("--import-file", "-i", help="Import agent from JSON file")
    args = parser.parse_args()

    if args.import_file:
        with open(args.import_file, 'r') as f:
            config = AgentConfig.from_dict(json.load(f))
        agent = Agent(config)
        print(f"Imported agent: {config.name} v{config.version}")
    elif args.config and os.path.exists(args.config):
        with open(args.config, 'r') as f:
            config = AgentConfig.from_dict(json.load(f))
        agent = Agent(config)
    else:
        # Create default agent
        config = create_default_agent()
        agent = Agent(config)
        agent.export("agent.json")
        print("Created default generic agent: agent.json")

    interactive_shell(agent)


if __name__ == "__main__":
    main()
