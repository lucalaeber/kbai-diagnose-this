"""
Knowledge Based AI - Programming assignment 3: Diagnose THIS
Group: 21
Authors: Luca Laber (s1089333), Nadezhda Kancheva (s1141095)
"""

from collections import deque


class TreeNode:
    """
    A node of the hitting set tree (HS-tree).

    An open node is labelled with a conflict set. A node is closed when no
    conflict set is left to resolve, and pruned when it can be discarded.
    Every edge from a node to a child is labelled with one component of the
    node's conflict set.
    """

    def __init__(self, parent=None, edge_label=None):
        """
        :param parent: the node above this one (None for the root)
        :param edge_label: the component on the edge from the parent to this node
        """
        self.parent = parent # the node above (None for the root)
        self.edge_label = edge_label # component on the edge from the parent
        self.children = [] # child nodes
        self.label = None # a conflict set
        self.status = "open" # open / closed / pruned

        # Components on the edges from the root to this node (the candidate hitting set).
        # Stored as a frozenset so subset and intersection checks are cheap.
        if parent is None:
            self.path = frozenset()
        else:
            self.path = parent.path | {edge_label}


def order_conflict_sets(conflict_sets, heuristic="default"):
    """
    Heuristic that decides which conflict set the tree expands first.
    The tree always picks the first conflict set that is not hit yet, so
    changing the order of the list changes which one is picked.

    :param conflict_sets: list of conflict sets (frozensets)
    :param heuristic: "default" (order as given), "smallest" or "largest" first
    :return: a list with the conflict sets in the chosen order
    """
    # keep the order we got
    if heuristic == "default":
        return list(conflict_sets)
    # shortest conflict sets first
    if heuristic == "smallest":
        return sorted(conflict_sets, key=len)
    # longest conflict sets first
    if heuristic == "largest":
        return sorted(conflict_sets, key=len, reverse=True)
    # stop with an error if the name is misspelled
    raise ValueError(f"Unknown heuristic: {heuristic}")


def find_unhit_conflict_set(path, conflict_sets):
    """
    Returns the first conflict set that has no component in common with the path,
    or None if the path hits every conflict set.

    :param path: frozenset of components on the path from the root to a node
    :param conflict_sets: list of conflict sets (frozensets)
    :return: a conflict set, or None
    """
    # check the conflict sets one by one
    for conflict_set in conflict_sets:
        if not path & conflict_set: # empty intersection: this set is not hit
            return conflict_set
    # every conflict set has been hit
    return None


def build_hitting_set_tree(conflict_sets, breadth_first=True, use_pruning=False):
    """
    Builds the HS-tree.

    :param conflict_sets: list of conflict sets (frozensets)
    :param breadth_first: True for BFS, False for DFS
    :param use_pruning: if True, a node is pruned when its path contains the
                        path of an already closed node, as it cannot lead to a
                        new minimal hitting set
    :return: the root node and the list of closed nodes
    """
    # start with only the top node of the tree
    root = TreeNode()
    # the nodes we still have to look at
    open_nodes = deque([root])
    # the nodes that turned out to be hitting sets
    closed_nodes = []

    # keep going until there are no nodes left
    while open_nodes:
        # BFS takes from the front of the queue, DFS from the back
        node = open_nodes.popleft() if breadth_first else open_nodes.pop()

        # "<=" means subset or equal, so duplicates of a closed path are pruned too
        # skip this node if it already contains a found hitting set
        if use_pruning and any(closed.path <= node.path for closed in closed_nodes):
            node.status = "pruned"
            continue

        # is there a conflict set this path does not hit yet?
        unhit_conflict_set = find_unhit_conflict_set(node.path, conflict_sets)

        if unhit_conflict_set is None:
            # every conflict set is hit, so node.path is a hitting set
            node.status = "closed"
            closed_nodes.append(node)
        else:
            # still a conflict set left: label the node and expand it
            node.label = unhit_conflict_set
            # make one branch for every component (sorted: same order every run)
            for component in sorted(unhit_conflict_set):
                child = TreeNode(parent=node, edge_label=component)
                node.children.append(child)
                # remember to look at this child later
                open_nodes.append(child)

    return root, closed_nodes


def filter_minimal_sets(sets):
    """
    Keeps only the minimal sets: those with no proper subset in the collection.

    :param sets: list of frozensets
    :return: list of the minimal frozensets
    """
    # the sets we decide to keep
    minimal_sets = []
    # check every set
    for candidate in sets:
        is_minimal = True
        # compare it with all the other sets
        for other in sets:
            if other < candidate:       # other is a proper subset of candidate
                is_minimal = False
                break
        # no smaller set was inside it, so keep it
        if is_minimal:
            minimal_sets.append(candidate)
    return minimal_sets


def run_hitting_set_algorithm(conflict_sets, breadth_first=True, use_pruning=False,
                              heuristic="default"):
    """
    Algorithm that handles the entire process from conflict sets to hitting sets

    With pruning on, many non-minimal hitting sets are never reached, so the
    first returned list is smaller than without pruning.

    :param conflict_sets: list of conflict sets as list
    :param breadth_first: True for BFS, False for DFS
    :param use_pruning: True to prune nodes that cannot be minimal
    :param heuristic: conflict set order: "default", "smallest" or "largest"
    :return: the hitting sets and minimal hitting sets as list of lists
    """
    # the tree code works with frozensets (fast intersection and subset checks)
    frozen_sets = []
    for conflict_set in conflict_sets:
        frozen_sets.append(frozenset(conflict_set))

    # put the conflict sets in the order of the chosen heuristic
    ordered_sets = order_conflict_sets(frozen_sets, heuristic)

    # build the tree (we only need the closed nodes, so _ ignores the root)
    _, closed_nodes = build_hitting_set_tree(ordered_sets, breadth_first, use_pruning)

    # the path of every closed node is a hitting set; drop duplicates but keep the order
    hitting_sets = []
    for node in closed_nodes:
        if node.path not in hitting_sets:
            hitting_sets.append(node.path)

    # remove the sets that contain a smaller hitting set
    minimal_hitting_sets = filter_minimal_sets(hitting_sets)

    # turn every hitting set back into a sorted list, so it is easy to read
    hitting_set_lists = []
    for hitting_set in hitting_sets:
        hitting_set_lists.append(sorted(hitting_set))

    # do the same for the minimal hitting sets
    minimal_set_lists = []
    for minimal_set in minimal_hitting_sets:
        minimal_set_lists.append(sorted(minimal_set))

    return hitting_set_lists, minimal_set_lists