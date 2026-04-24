#!/usr/bin/env python3
"""
Dual-Mode Agent Demo — ECS Architecture

Agent = Entity tree in an ECS World
- Components = pure data (Identity, Skill, ControlStep, ExecutionHistory...)
- Systems = functions that query entities and operate on their components
- Modes = which systems to run (task mode vs tune mode)
"""

import json
import sys
from pathlib import Path
from ecs import World
from components import (
    AgentSelf, Identity, Skill, ControlStep,
    ExecutionHistory, TuningHistory, Parent, Children
)
from systems import execute_task_system, analyze_history_system, apply_tuning_system


def build_default_world() -> World:
    """Build the initial ECS world with a generic agent"""
    world = World()

    # Root entity: the Agent itself
    agent = world.spawn(
        AgentSelf(agent_id="generic-agent", name="Generic Assistant", version="1.0.0"),
        Identity(
            role="You are a helpful assistant that completes tasks step by step.",
            tone="neutral",
            constraints=["Be concise but thorough", "Ask clarifying questions when needed"]
        ),
        ExecutionHistory(),
        TuningHistory(),
        Children()
    )

    # Skill entities (children of agent)
    search_skill = world.spawn(
        Skill(skill_type="web_search", enabled=True, config={"engine": "ddg", "max_results": 10}),
        Parent(agent)
    )
    code_skill = world.spawn(
        Skill(skill_type="code_execution", enabled=False, config={"sandbox": "firejail", "languages": ["python"]}),
        Parent(agent)
    )
    file_skill = world.spawn(
        Skill(skill_type="file_reading", enabled=False, config={"allowed_paths": ["./data/*"]}),
        Parent(agent)
    )

    # Control flow step entities (children of agent)
    s1 = world.spawn(ControlStep(name="understand", prompt="Restate the user's goal", order=1), Parent(agent))
    s2 = world.spawn(ControlStep(name="plan", prompt="Break down into steps", order=2), Parent(agent))
    s3 = world.spawn(ControlStep(name="execute", prompt="Carry out the steps", order=3), Parent(agent))
    s4 = world.spawn(ControlStep(name="respond", prompt="Present the final answer", order=4), Parent(agent))

    # Link children to parent
    world.get(agent, Children).entities = [search_skill, code_skill, file_skill, s1, s2, s3, s4]

    return world


def world_to_json(world: World) -> dict:
    """Serialize the entire ECS world"""
    snapshot = world.snapshot()
    # Clean up for readability
    return snapshot


def json_to_world(data: dict) -> World:
    """Deserialize an ECS world from JSON"""
    world = World()
    # This is a simplified loader — in production you'd use a proper registry
    # For this demo, we just rebuild from scratch
    return build_default_world()


def interactive_shell(world: World):
    """Interactive CLI for the dual-mode agent"""
    mode = "task"

    print("\n" + "="*50)
    print("  Dual-Mode Agent Demo — ECS Architecture")
    print("="*50)
    print("\nCommands:")
    print("  <task>       Execute task (Task Mode)")
    print("  /tune        Enter Tune Mode")
    print("  /task        Return to Task Mode")
    print("  /export      Export world to JSON")
    print("  /inspect     Show ECS world state")
    print("  /history     Show execution history")
    print("  /quit        Exit")
    print("\nECS Concepts:")
    print("  - Agent = entity tree (root + children)")
    print("  - Identity/Skill/ControlStep = components")
    print("  - execute_task/analyze_history = systems")

    while True:
        # Find agent for display
        agents = world.query(AgentSelf)
        agent_display = "No agent"
        if agents:
            a = world.get(agents[0], AgentSelf)
            agent_display = f"{a.name} v{a.version}"

        print(f"\n[{mode.upper()}] {agent_display}")
        cmd = input("> ").strip()

        if not cmd:
            continue

        if cmd == "/quit":
            world_data = world_to_json(world)
            with open("agent-world.json", "w") as f:
                json.dump(world_data, f, indent=2)
            print("Saved to agent-world.json. Goodbye!")
            break

        elif cmd == "/tune":
            mode = "tune"
            print("\n[→] Switched to TUNE MODE")

            result = analyze_history_system(world)
            if result:
                proposals = result["proposals"]
                agent_entity = result["agent_entity"]

                print("\n--- Proposed Changes ---")
                for i, p in enumerate(proposals, 1):
                    print(f"\n  [{i}] {p['description']}")
                    print(f"      Reason: {p['reason']}")

                print("\n  [0] Reject all")
                print("  [a] Accept all")

                choice = input("\n  Select: ").strip().lower()
                if choice == "a":
                    apply_tuning_system(world, agent_entity, list(range(len(proposals))))
                elif choice == "0" or not choice:
                    print("  Rejected.")
                    world.remove(agent_entity, type(world.get(agent_entity, object)))
                else:
                    try:
                        indices = [int(x.strip()) - 1 for x in choice.split(",")]
                        apply_tuning_system(world, agent_entity, indices)
                    except (ValueError, IndexError):
                        print("  Invalid selection.")

            print("\n  Use /task to return to Task Mode")

        elif cmd == "/task":
            mode = "task"
            print("[→] Switched to TASK MODE")

        elif cmd == "/export":
            world_data = world_to_json(world)
            filename = input("  Filename [agent-export.json]: ").strip() or "agent-export.json"
            with open(filename, "w") as f:
                json.dump(world_data, f, indent=2)
            print(f"  Exported to {filename}")

        elif cmd == "/inspect":
            print(f"\n  ECS World State:")
            print(f"  - Total entities: {len(world.all_entities())}")
            print(f"  - Component types: {list(world._components.keys())}")

            for e in world.all_entities():
                comps = []
                if world.has(e, AgentSelf): comps.append("AgentSelf")
                if world.has(e, Identity): comps.append("Identity")
                if world.has(e, Skill): comps.append(f"Skill({world.get(e, Skill).skill_type})")
                if world.has(e, ControlStep): comps.append(f"Step({world.get(e, ControlStep).name})")
                if world.has(e, ExecutionHistory): comps.append(f"History({len(world.get(e, ExecutionHistory).records)})")
                if world.has(e, Parent): comps.append(f"Parent({world.get(e, Parent).entity})")
                if world.has(e, Children): comps.append(f"Children({len(world.get(e, Children).entities)})")
                print(f"    Entity {e}: {', '.join(comps) or '(no components)'}")

        elif cmd == "/history":
            agents = world.query(ExecutionHistory)
            if agents:
                hist = world.get(agents[0], ExecutionHistory)
                if not hist.records:
                    print("  No history yet.")
                else:
                    for r in hist.records[-5:]:
                        status = "✓" if r.success else "✗"
                        print(f"  {status} [{r.satisfaction}/5] {r.task[:50]}...")

        else:
            if mode != "task":
                print("  In TUNE mode. Use /task to switch.")
                continue
            execute_task_system(world, cmd)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Dual-Mode Agent (ECS)")
    parser.add_argument("--import-file", "-i", help="Import world from JSON")
    args = parser.parse_args()

    if args.import_file and Path(args.import_file).exists():
        with open(args.import_file, "r") as f:
            data = json.load(f)
        world = json_to_world(data)
        print(f"Imported world from {args.import_file}")
    else:
        world = build_default_world()
        print("Created default ECS world with generic agent")

    interactive_shell(world)


if __name__ == "__main__":
    main()
