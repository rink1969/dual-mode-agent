"""
Systems — pure functions that operate on the ECS World.

Systems query entities by their components and perform operations.
No system owns any data; all state lives in the World.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from ecs import World
from components import (
    AgentSelf, Identity, Skill, ControlStep,
    ExecutionHistory, ExecutionRecord, TuningProposal, TuningHistory
)


def execute_task_system(world: World, task: str) -> Dict[str, Any]:
    """
    Task Mode System:
    Find the agent entity, execute its control flow steps sequentially.
    Record the execution in ExecutionHistory.
    """
    # Query: find the root agent (has AgentSelf + Identity + ExecutionHistory)
    agents = world.query(AgentSelf, Identity, ExecutionHistory)
    if not agents:
        raise RuntimeError("No agent found in world")

    agent_entity = agents[0]
    agent_self = world.get(agent_entity, AgentSelf)
    identity = world.get(agent_entity, Identity)
    history = world.get(agent_entity, ExecutionHistory)

    print(f"\n{'='*50}")
    print(f"TASK: {task}")
    print(f"AGENT: {agent_self.name} v{agent_self.version}")
    print(f"{'='*50}")

    # Query all ControlSteps, sort by order
    step_entities = world.query(ControlStep)
    steps = [(e, world.get(e, ControlStep)) for e in step_entities]
    steps.sort(key=lambda x: x[1].order)

    results = []
    for entity, step in steps:
        print(f"\n[Step {step.order}/{len(steps)}] {step.name}")
        print(f"  Prompt: {step.prompt}")

        # Simulate execution (user input or mock)
        result = input(f"  Result for '{step.name}': ").strip()
        if not result:
            result = f"[simulated {step.name}]"

        results.append({"name": step.name, "result": result})
        print(f"  ✓ Done")

    # Collect feedback
    print(f"\n{'-'*50}")
    sat_input = input("  Satisfied? (1-5, or 'no'): ").strip()
    success = sat_input.lower() != "no"
    satisfaction = int(sat_input) if sat_input.isdigit() else (3 if success else 1)
    notes = input("  Notes? (optional): ").strip()

    # Add record to history component (mutate in place)
    record = ExecutionRecord(
        timestamp=datetime.now().isoformat(),
        task=task,
        results=results,
        success=success,
        satisfaction=satisfaction,
        notes=notes
    )
    history.records.append(record)

    print(f"\n[✓] Task done. Satisfaction: {satisfaction}/5")
    return {"success": success, "records": results}


def analyze_history_system(world: World) -> Optional[Dict[str, Any]]:
    """
    Tune Mode System (Part 1):
    Analyze ExecutionHistory on the agent entity.
    Generate a TuningProposal with specific changes.
    """
    agents = world.query(AgentSelf, ExecutionHistory)
    if not agents:
        print("  No agent found.")
        return None

    agent_entity = agents[0]
    agent_self = world.get(agent_entity, AgentSelf)
    history = world.get(agent_entity, ExecutionHistory)

    recent = history.records[-5:] if len(history.records) >= 2 else []
    if len(recent) < 2:
        print("  Need at least 2 executions to analyze.")
        return None

    low_sat = [r for r in recent if r.satisfaction and r.satisfaction <= 3]
    failed = [r for r in recent if not r.success]

    print(f"\n{'='*50}")
    print("TUNE MODE: Analyzing execution history")
    print(f"{'='*50}")
    print(f"  Agent: {agent_self.name} v{agent_self.version}")
    print(f"  Recent executions: {len(recent)}")
    print(f"  Low satisfaction (≤3): {len(low_sat)}")
    print(f"  Failed: {len(failed)}")

    if not low_sat and not failed:
        print("  Performance looks good. No changes needed.")
        return None

    proposals = []

    # Proposal: increase search depth
    if any("deep" in r.notes.lower() or "more" in r.notes.lower() for r in low_sat if r.notes):
        proposals.append({
            "description": "Increase web_search max_results",
            "target_component": "Skill",
            "target_skill": "web_search",
            "action": "update_config",
            "field": "max_results",
            "from_value": 10,
            "to_value": 20,
            "reason": "User requested deeper/more comprehensive results"
        })

    # Proposal: add verify step
    has_verify = any(world.get(e, ControlStep).name == "verify"
                     for e in world.query(ControlStep))
    if not has_verify and any("source" in r.notes.lower() for r in low_sat if r.notes):
        max_order = max(world.get(e, ControlStep).order for e in world.query(ControlStep))
        proposals.append({
            "description": "Add verification step to control flow",
            "target_component": "ControlStep",
            "action": "spawn",
            "component_data": {
                "name": "verify",
                "prompt": "Verify all claims against original sources and cite them",
                "order": max_order + 1
            },
            "reason": "User noted missing source verification"
        })

    # Proposal: enable a disabled skill
    skill_entities = world.query(Skill)
    for se in skill_entities:
        sk = world.get(se, Skill)
        if not sk.enabled:
            if any(sk.skill_type in r.notes.lower().replace(" ", "_") for r in low_sat if r.notes):
                proposals.append({
                    "description": f"Enable {sk.skill_type} skill",
                    "target_component": "Skill",
                    "target_skill": sk.skill_type,
                    "action": "update_field",
                    "field": "enabled",
                    "from_value": False,
                    "to_value": True,
                    "reason": f"User indicated need for {sk.skill_type}"
                })

    # Proposal: add constraint
    if any("wrong" in r.notes.lower() or "incorrect" in r.notes.lower() for r in failed if r.notes):
        identity = world.get(agent_entity, Identity)
        new_constraint = "Double-check all facts before responding"
        if new_constraint not in identity.constraints:
            proposals.append({
                "description": "Add fact-checking constraint",
                "target_component": "Identity",
                "action": "append_list",
                "field": "constraints",
                "value": new_constraint,
                "reason": "Recent outputs contained factual errors"
            })

    if not proposals:
        print("  No automatic proposals generated. Consider manual editing.")
        return None

    # Attach proposal to agent entity
    world.attach(agent_entity, TuningProposal(proposals=proposals))

    return {
        "agent_entity": agent_entity,
        "proposals": proposals
    }


def apply_tuning_system(world: World, agent_entity: int, selected_indices: List[int]) -> bool:
    """
    Tune Mode System (Part 2):
    Apply selected proposals from the TuningProposal component.
    Mutates components on the relevant entities.
    """
    proposal_comp = world.get(agent_entity, TuningProposal)
    if not proposal_comp:
        print("  No tuning proposal found.")
        return False

    agent_self = world.get(agent_entity, AgentSelf)
    changes_made = []

    for idx in selected_indices:
        prop = proposal_comp.proposals[idx]

        if prop["action"] == "update_config":
            # Find skill entity
            for se in world.query(Skill):
                sk = world.get(se, Skill)
                if sk.skill_type == prop["target_skill"]:
                    sk.config[prop["field"]] = prop["to_value"]
                    changes_made.append(prop["description"])
                    break

        elif prop["action"] == "update_field":
            for se in world.query(Skill):
                sk = world.get(se, Skill)
                if sk.skill_type == prop["target_skill"]:
                    setattr(sk, prop["field"], prop["to_value"])
                    changes_made.append(prop["description"])
                    break

        elif prop["action"] == "spawn":
            # Spawn a new ControlStep entity as child of agent
            data = prop["component_data"]
            step_entity = world.spawn(ControlStep(
                name=data["name"],
                prompt=data["prompt"],
                order=data["order"]
            ))
            world.attach(step_entity, Parent(agent_entity))
            # Update agent's Children component
            children_comp = world.get(agent_entity, Children)
            if children_comp:
                children_comp.entities.append(step_entity)
            changes_made.append(prop["description"])

        elif prop["action"] == "append_list":
            identity = world.get(agent_entity, Identity)
            getattr(identity, prop["field"]).append(prop["value"])
            changes_made.append(prop["description"])

    # Bump version
    parts = agent_self.version.split(".")
    parts[-1] = str(int(parts[-1]) + 1)
    agent_self.version = ".".join(parts)

    # Record in tuning history
    tuning_hist = world.get(agent_entity, TuningHistory)
    if not tuning_hist:
        tuning_hist = TuningHistory()
        world.attach(agent_entity, tuning_hist)

    tuning_hist.entries.append({
        "tuned_at": datetime.now().isoformat(),
        "changes": changes_made,
        "trigger": f"Tune Mode after {len(world.get(agent_entity, ExecutionHistory).records)} executions"
    })

    # Mark proposal as accepted and remove it
    proposal_comp.accepted = True
    world.remove(agent_entity, TuningProposal)

    print(f"\n[✓] Applied {len(changes_made)} changes. New version: {agent_self.version}")
    return True
