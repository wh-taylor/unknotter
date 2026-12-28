from unknotter.diagram import LinkDiagram, Edge, PDNotation

def reverse(self: LinkDiagram) -> LinkDiagram:
    """Reverse the orientation of a diagram.

    Parameters
    ----------
    self : LinkDiagram
        LinkDiagram to reverse.

    Returns
    -------
    LinkDiagram
        A diagram with the opposite orientation.
    """
    mapping = {
        edge: component[-index % len(component)]
        for component in self.components_edges
        for index, edge in enumerate(component)
    }
    return LinkDiagram(
        [
            (mapping[c], mapping[d], mapping[a], mapping[b])
            for a, b, c, d in self.crossings
        ],
        incoming_over=self.incoming_over,
        crossingless_components=self.crossingless_components,
    )


def reflect(self: LinkDiagram) -> LinkDiagram:
    """Reflect a diagram, producing its mirror image.

    Parameters
    ----------
    self : LinkDiagram
        LinkDiagram to reflect.

    Returns
    -------
    LinkDiagram
        A diagram of the reflected link.
    """
    return LinkDiagram(
        [(a, d, c, b) for (a, b, c, d) in self.crossings],
        incoming_over=[4 - position for position in self.incoming_over],
        crossingless_components=self.crossingless_components,
    )

def disjoint_union(self: LinkDiagram, *others: LinkDiagram) -> LinkDiagram:
    """Return the disjoint union of this diagram and any additional diagrams.

    Parameters
    ----------
    self : LinkDiagram
        First diagram in the union.
    *others : LinkDiagram
        Additional diagrams to include.

    Returns
    -------
    LinkDiagram
        A diagram containing all input components as a disjoint union.

    Raises
    ------
    ValueError
        If any diagrams combined are invalid.
    """
    result = self
    for other in others:
        result = _disjoint_union(result, other)
    return result

def _disjoint_union(self: LinkDiagram, other: LinkDiagram) -> LinkDiagram:
    """Combine two valid diagrams without joining their components.

    Parameters
    ----------
    self, other : LinkDiagram
        Diagrams to combine.

    Returns
    -------
    LinkDiagram
        Their disjoint union with non-overlapping edge labels.

    Raises
    ------
    ValueError
        If either diagram is invalid.
    """
    if not self.is_valid() or not other.is_valid():
        raise ValueError("cannot combine invalid diagrams.")

    other_shifted = other._shift_unbounded(2 * len(self.crossings))
    return LinkDiagram(
        self.pd_code + other_shifted.pd_code,
        incoming_over=self.incoming_over + other.incoming_over,
        crossingless_components=self.crossingless_components + other.crossingless_components,
    )


def _head_occurrences(
    diagram: LinkDiagram, edge_shift: int, crossing_shift: int
) -> dict[Edge, tuple[int, int]]:
    """Locate the forward-facing crossing occurrence of every edge.

    Parameters
    ----------
    diagram : LinkDiagram
        LinkDiagram whose edges are located.
    edge_shift : int
        Offset applied to the edge keys.
    crossing_shift : int
        Offset applied to crossing indices.

    Returns
    -------
    dict of Edge to tuple of int
        Edge labels mapped to ``(crossing_index, edge_index)`` pairs.

    Raises
    ------
    ValueError
        If an edge has no oriented crossing occurrence.
    """
    result: dict[Edge, tuple[int, int]] = {}
    for edge in range(1, 2 * len(diagram.crossings) + 1):
        try:
            crossing_index, edge_index = diagram._get_forth_index(edge)
        except ValueError as error:
            raise ValueError("join requires oriented diagram edges.") from error
        result[edge + edge_shift] = (
            crossing_index + crossing_shift,
            edge_index,
        )
    return result


def _forward_occurrences(
    diagram: LinkDiagram, edge: Edge, crossing_shift: int = 0
) -> list[tuple[int, int]]:
    """Find all crossing ports where ``edge`` faces its next edge.

    Parameters
    ----------
    diagram : LinkDiagram
        LinkDiagram containing the edge.
    edge : Edge
        Edge whose forward-facing occurrences are found.
    crossing_shift : int, default=0
        Offset applied to returned crossing indices.

    Returns
    -------
    list of tuple of int
        ``(crossing_index, edge_index)`` positions for the edge.
    """
    crossing_index, edge_index = diagram._get_forth_index(edge)
    return [(crossing_index + crossing_shift, edge_index)]


def _build_joined_candidate(
    original_crossings: list[list[Edge]],
    heads: dict[Edge, tuple[int, int]],
    self_edge: Edge,
    shifted_other_edge: Edge,
    self_head: tuple[int, int],
    other_head: tuple[int, int],
    incoming_over: tuple[int, ...],
    crossingless_components: int,
) -> LinkDiagram | None:
    """Build and validate a candidate diagram formed by splicing edge cycles.

    Parameters
    ----------
    original_crossings : list of list of Edge
        Combined, unmodified PD code of the input diagrams.
    heads : dict of Edge to tuple of int
        Forward-facing crossing occurrence for each edge.
    self_edge, shifted_other_edge : Edge
        Edge labels being joined in the combined PD code.
    self_head, other_head : tuple of int
        Selected crossing ports for the two joined edges.

    Returns
    -------
    LinkDiagram or None
        The joined diagram if this splice produces valid oriented edge cycles;
        otherwise, ``None``.
    """
    crossings = [crossing.copy() for crossing in original_crossings]
    self_next_index = (self_head[1] + 2) % 4
    other_next_index = (other_head[1] + 2) % 4
    self_next = crossings[self_head[0]][self_next_index]
    other_next = crossings[other_head[0]][other_next_index]
    crossings[self_head[0]][self_next_index] = other_next
    crossings[other_head[0]][other_next_index] = self_next

    candidate_heads = heads.copy()
    candidate_heads[self_edge] = self_head
    candidate_heads[shifted_other_edge] = other_head
    next_edges = {
        edge: crossings[crossing_index][(edge_index + 2) % 4]
        for edge, (crossing_index, edge_index) in candidate_heads.items()
    }
    if set(next_edges.values()) != set(next_edges):
        return None

    unvisited = set(next_edges)
    components: list[list[Edge]] = []
    while unvisited:
        start = min(unvisited)
        component = []
        edge = start
        while edge in unvisited:
            unvisited.remove(edge)
            component.append(edge)
            edge = next_edges[edge]
        if edge != start:
            return None
        components.append(component)

    relabeling: dict[Edge, Edge] = {}
    next_label = 1
    for component in components:
        for edge in component:
            relabeling[edge] = next_label
            next_label += 1

    joined_code: PDNotation = [
        (
            relabeling[a],
            relabeling[b],
            relabeling[c],
            relabeling[d],
        )
        for a, b, c, d in crossings
    ]
    joined = LinkDiagram(
        joined_code, incoming_over=incoming_over,
        crossingless_components=crossingless_components,
    )
    if not joined.is_valid():
        return None
    try:
        for edge in next_edges:
            joined._get_forth_index(relabeling[edge])
    except ValueError:
        return None
    return joined


def connected_sum(self: LinkDiagram, *others: LinkDiagram) -> LinkDiagram:
    """Return the connected sum of this knot and any additional knot diagrams.

    Parameters
    ----------
    self : LinkDiagram
        First knot diagram in the sum.
    *others : LinkDiagram
        Additional knot diagrams to sum.

    Returns
    -------
    LinkDiagram
        The resulting connected-sum diagram.

    Raises
    ------
    ValueError
        If an input is invalid or has more than one component.
    """
    result = self
    for other in others:
        result = _connected_sum(result, other)
    return result

def _connected_sum(self: LinkDiagram, other: LinkDiagram) -> LinkDiagram:
    """Join two valid one-component diagrams.

    Parameters
    ----------
    self, other : LinkDiagram
        Knot diagrams to join.

    Returns
    -------
    LinkDiagram
        Their connected sum.

    Raises
    ------
    ValueError
        If either input is invalid or is not a knot diagram.
    """
    if not self.is_valid() or not other.is_valid():
        raise ValueError("cannot combine invalid diagrams.")
    if self.n_components != 1 or other.n_components != 1:
        raise ValueError("connected_sum requires knot diagrams.")
    if self.crossingless_components:
        return other
    if other.crossingless_components:
        return self

    return join(self, other, self.components_edges[0][0], other.components_edges[0][0])

def join(self: LinkDiagram, other: LinkDiagram, self_edge: Edge, other_edge: Edge) -> LinkDiagram:
    """Join the components containing two selected edges.

    Parameters
    ----------
    self, other : LinkDiagram
        Diagrams to join.
    self_edge, other_edge : Edge
        Edge labels identifying the components to join.

    Returns
    -------
    LinkDiagram
        A diagram in which the selected components have been joined.

    Raises
    ------
    ValueError
        If either diagram is invalid, an edge is outside its diagram, or the
        selected edges cannot be joined as oriented cycles.
    """
    if not self.is_valid() or not other.is_valid():
        raise ValueError("cannot combine invalid diagrams.")
    if type(self_edge) is not int or self_edge not in range(
        1, 2 * len(self.crossings) + 1
    ):
        raise ValueError("self_edge must belong to the first diagram.")
    if type(other_edge) is not int or other_edge not in range(
        1, 2 * len(other.crossings) + 1
    ):
        raise ValueError("other_edge must belong to the second diagram.")

    edge_offset = 2 * len(self.crossings)
    crossing_offset = len(self.crossings)
    shifted_other_edge = other_edge + edge_offset

    heads = _head_occurrences(self, 0, 0)
    heads.update(_head_occurrences(other, edge_offset, crossing_offset))
    original_crossings = [list(crossing) for crossing in self.crossings]
    original_crossings.extend(
        list(crossing)
        for crossing in other._shift_unbounded(edge_offset).crossings
    )

    self_heads = _forward_occurrences(self, self_edge)
    other_heads = _forward_occurrences(other, other_edge, crossing_offset)
    for self_head in self_heads:
        for other_head in other_heads:
            joined = _build_joined_candidate(
                original_crossings,
                heads,
                self_edge,
                shifted_other_edge,
                self_head,
                other_head,
                self.incoming_over + other.incoming_over,
                self.crossingless_components + other.crossingless_components,
            )
            if joined is not None:
                return joined
    raise ValueError("the selected edges could not be joined.")
