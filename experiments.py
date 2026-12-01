"""
Knowledge Based AI - Programming assignment 3: Diagnose THIS
Group: 21
Authors: Luca Laber (s1089333), Nadezhda Kancheva (s1141095)
"""

import csv
import os
import statistics
import time
import timeit
from itertools import combinations, product

from conflictsets import ConflictSetRetriever
from hittingsets import (build_hitting_set_tree, order_conflict_sets, run_hitting_set_algorithm)


def get_conflict_sets(circuit_id: int) -> list[set]:
    """
    Retrieve all conflict sets for the given circuit number.
    """
    # find the circuit file and read its conflict sets
    circuit_path = os.path.join("circuits", f"circuit{circuit_id}.txt")
    retriever = ConflictSetRetriever(circuit_path)
    # turn each list into a set so they are easy to compare
    conflict_sets = []
    for conflict_set in retriever.retrieve_conflict_sets():
        conflict_sets.append(set(conflict_set))
    return conflict_sets


def brute_force_hitting_sets(conflict_sets: list[set]) -> list[set]:
    """
    Compute all minimal hitting sets by testing component subsets from smallest to largest.
    """
    # no conflicts: nothing needs to be hit
    if not conflict_sets:
        return [set()]

    # all components that appear in any conflict set
    components = sorted({component for cs in conflict_sets for component in cs})
    # this is our answer key, found without using the tree
    minimal_sets: list[set] = []

    # try small groups first, then bigger ones
    for size in range(1, len(components) + 1):
        for candidate in combinations(components, size):
            candidate_set = set(candidate)
            # Skip supersets of already-found minimal hitting sets
            if any(minimal.issubset(candidate_set) for minimal in minimal_sets):
                continue
            # keep the group if it shares a component with every conflict set
            if all(candidate_set & cs for cs in conflict_sets):
                minimal_sets.append(candidate_set)

    return minimal_sets


def count_nodes(node):
    """
    Count all nodes and pruned nodes in the tree below (and including) this node.
    """
    # start by counting this node itself
    total, pruned = 1, 1 if node.status == "pruned" else 0

    # add the counts of every child (the function calls itself)
    for child in node.children:
        child_total, child_pruned = count_nodes(child)
        total += child_total
        pruned += child_pruned
    return total, pruned


def build_and_run_hs_tree(conflict_sets, breadth_first, pruning, heuristic):
    """
    Build the hitting set tree, count its nodes and collect the hitting sets.
    """
    # the tree needs frozensets, put in the order the heuristic chooses
    frozen_sets = [frozenset(conflict_set) for conflict_set in conflict_sets]
    ordered_sets = order_conflict_sets(frozen_sets, heuristic)

    # build the tree so we can count its nodes
    root, _ = build_hitting_set_tree(ordered_sets, breadth_first, pruning)
    total_nodes, pruned_nodes = count_nodes(root)

    # run the full algorithm to get the hitting sets
    listed_sets, minimal_sets = run_hitting_set_algorithm(
        conflict_sets, breadth_first, pruning, heuristic)

    return {
        "total_nodes": total_nodes,
        "pruned_nodes": pruned_nodes,
        "listed_sets": listed_sets,
        "minimal_sets": minimal_sets,
    }

def run_benchmark(
    circuits=range(1, 8),
    search_strategies=("BFS", "DFS"),
    pruning_options=(True, False),
    heuristics=("default", "smallest", "largest"),
    repeat: int = 20,
    number: int = 100,
    output_csv: str = "results.csv",
) -> None:
    """
    Benchmark hitting-set configurations across all circuits and write metrics to CSV.
    """
    # one row of results per circuit and setting
    rows = []

    # go through every circuit
    for circuit_id in circuits:
        # Get conflict sets once and time it
        t0 = time.perf_counter()
        conflict_sets = get_conflict_sets(circuit_id)
        conflict_time = time.perf_counter() - t0

        # Compute ground-truth minimal hitting sets via brute force
        # frozensets let us compare answers without caring about order
        expected_minimal = {frozenset(s) for s in brute_force_hitting_sets(conflict_sets)}

        # Iterate over all parameter settings
        # every combination of search, pruning and heuristic (12 in total)
        settings = product(search_strategies, pruning_options, heuristics)
        for strategy, pruning, heuristic in settings:
            # the algorithm expects True (BFS) or False (DFS)
            breadth_first = strategy == "BFS"

            # Build tree and run once to collect node and set counts
            # get the node counts and hitting sets for this setting
            tree_stats = build_and_run_hs_tree(
                conflict_sets=conflict_sets,
                breadth_first=breadth_first,
                pruning=pruning,
                heuristic=heuristic,
            )

            # take the results out of the dictionary
            total_nodes = tree_stats["total_nodes"]
            pruned_nodes = tree_stats["pruned_nodes"]
            listed_sets = tree_stats["listed_sets"]
            minimal_sets = tree_stats["minimal_sets"]

            # Verify correctness without aborting the benchmark
            actual_minimal = {frozenset(s) for s in minimal_sets}
            # True if our answer is the same as the answer key
            is_correct = actual_minimal == expected_minimal
            # warns, but keep running
            if not is_correct:
                print(
                    f"WARNING: Mismatch on circuit {circuit_id} "
                    f"({strategy}, pruning={pruning}, heuristic={heuristic}): "
                    f"got {actual_minimal}, expected {expected_minimal}"
                )

            # Time only run_hitting_set_algorithm
            # measure 20 times, running the algorithm 100 times each
            batch_times = timeit.repeat(
                lambda: run_hitting_set_algorithm(
                    conflict_sets,
                    breadth_first=breadth_first,
                    use_pruning=pruning,
                    heuristic=heuristic,
                ),
                repeat=repeat,
                number=number,
            )
            # middle value, divided to get the time of one run
            median_time = statistics.median(batch_times) / number

            # save the results of this setting
            rows.append(
                {
                    "circuit": circuit_id,
                    "conflict_time_s": conflict_time,
                    "strategy": strategy,
                    "pruning": pruning,
                    "heuristic": heuristic,
                    "total_nodes": total_nodes,
                    "pruned_nodes": pruned_nodes,
                    "listed_sets_count": len(listed_sets),
                    "minimal_sets_count": len(minimal_sets),
                    "correct": is_correct,
                    "median_time_s": median_time,
                }
            )

    # only make the file if there are results
    if rows:
        with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            # first the column names, then all the rows
            writer.writeheader()
            writer.writerows(rows)

if __name__ == "__main__":
    run_benchmark()