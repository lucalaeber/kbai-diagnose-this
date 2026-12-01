"""
Knowledge Based AI - Programming assignment 3: Diagnose THIS
Group: 21
Authors: Luca Laber (s1089333), Nadezhda Kancheva (s1141095)
"""

from circuitplotter import plot_circuit
from guesscomponentsgame import choose_components, score_function
from conflictsets import ConflictSetRetriever
from hittingsets import run_hitting_set_algorithm
from os.path import join

if __name__ == '__main__':

    # which circuit to run (change the number to try another one)
    document = "circuit1.txt"

    # set to True to guess the conflict sets yourself first
    game = False

    # Settings of the hitting set algorithm:
    breadth_first = True    # True for BFS, False for DFS
    use_pruning = False     # True to prune nodes that cannot be minimal
    heuristic = "default"   # conflict set order: "default", "smallest" or "largest"

    # It only makes sense to play the game if you have the hitting set algorithm implemented.
    if game:
        # If you play the game, choose conflict sets, compute hitting sets:
        plot_circuit(document)
        chosen_conflict_sets = choose_components()
        print("Your chosen conflict sets:", chosen_conflict_sets)
        chosen_hitting_sets, chosen_minimal_hitting_sets = run_hitting_set_algorithm(chosen_conflict_sets)
        print("Your hitting sets:", chosen_hitting_sets)
        print("Your minimal hitting sets:", chosen_minimal_hitting_sets, "\n")

    # Collect conflict sets:
    # read the circuit file and find its conflict sets
    csr = ConflictSetRetriever(join("circuits", document))
    conflict_sets = csr.retrieve_conflict_sets()
    print("Actual conflict sets:", conflict_sets)

    # Collect minimal hitting sets:
    # no conflicts means the circuit behaves as expected
    if len(conflict_sets) == 0:
        print("This circuit works correctly, there are no faulty components!")
    else:
        # run our algorithm with the settings from above
        hitting_sets, minimal_hitting_sets = run_hitting_set_algorithm(
            conflict_sets, breadth_first, use_pruning, heuristic)
        print("Hitting sets:", hitting_sets)
        print("Minimal hitting sets:", minimal_hitting_sets, "\n")

    # Give score on similarity between the two sets:
    if game:
        score = score_function(conflict_sets, chosen_conflict_sets)
        print(f"Your score: {score:.2f}%")