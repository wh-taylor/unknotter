from tests.__init__ import *


def test_disjoint_union_relabels_edges_and_preserves_components():
    first = TREFOIL
    second = HOPF_LINK

    union = disjoint_union(first, second)

    assert union.is_valid()
    assert union.n_components == first.n_components + second.n_components
    assert len(union.pd_code) == len(first.pd_code) + len(second.pd_code)
    assert union.pd_code[: len(first.pd_code)] == first.pd_code
    assert union.pd_code[len(first.pd_code) :] == tuple(
        tuple(edge + 2 * len(first.pd_code) for edge in crossing)
        for crossing in second.pd_code
    )


def test_join_merges_only_the_selected_components():
    first = HOPF_LINK
    second = TREFOIL

    joined = join(first, second, 1, 1)

    assert joined.is_valid()
    assert joined.n_components == first.n_components + second.n_components - 1
    assert len(joined.pd_code) == len(first.pd_code) + len(second.pd_code)
    assert first == HOPF_LINK
    assert second == TREFOIL


def test_join_works_for_every_edge_pair_in_hopf_link_and_trefoil():
    first = HOPF_LINK
    second = TREFOIL

    for self_edge in range(1, 2 * len(first.pd_code) + 1):
        for other_edge in range(1, 2 * len(second.pd_code) + 1):
            joined = join(first, second, self_edge, other_edge)

            assert joined.is_valid()
            assert joined.n_components == first.n_components + second.n_components - 1
            for edge in range(1, 2 * len(joined.pd_code) + 1):
                joined._get_forth_index(edge)


def test_connected_sum_accepts_generic_knot_diagrams():
    composite_knot = join(TREFOIL, TREFOIL, 1, 1)
    other_knot = FIGURE_EIGHT

    result = connected_sum(composite_knot, other_knot)

    assert result.is_valid()
    assert result.n_components == 1
    assert len(result.pd_code) == len(composite_knot.pd_code) + len(other_knot.pd_code)


def test_connected_sum_rejects_link_diagrams():
    with pytest.raises(ValueError, match="requires knot diagrams"):
        connected_sum(HOPF_LINK, TREFOIL)


def test_crossingless_unknot_is_connected_sum_identity():
    assert connected_sum(UNKNOT, TREFOIL).identical(TREFOIL)
    assert connected_sum(TREFOIL, UNKNOT).identical(TREFOIL)
    assert connected_sum(UNKNOT, UNKNOT) == UNKNOT


def test_operations_preserve_crossingless_components():
    diagram = disjoint_union(HOPF_LINK, UNLINK)

    assert reflect(diagram).crossingless_components == 2
    assert reverse(diagram).crossingless_components == 2
    assert join(diagram, TREFOIL, 1, 1).crossingless_components == 2
    assert diagram.sublink(2, 3) == UNLINK
    assert HOPF_LINK.sublink(0) == UNKNOT


def test_join_rejects_edges_outside_their_diagrams():
    with pytest.raises(ValueError, match="self_edge"):
        join(TREFOIL, FIGURE_EIGHT, 0, 1)

    with pytest.raises(ValueError, match="other_edge"):
        join(TREFOIL, FIGURE_EIGHT, 1, 9)


@pytest.mark.parametrize("positions", [(1, 3, 3), (3, 1, 3)])
def test_symmetries_and_union_preserve_explicit_orientation(positions):
    diagram = LinkDiagram(
        [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)],
        incoming_over=positions,
    )

    assert reverse(reverse(diagram)).identical(diagram)
    assert reflect(reflect(diagram)).identical(diagram)
    assert get_writhe(reverse(diagram)) == get_writhe(diagram)
    assert get_writhe(reflect(diagram)) == -get_writhe(diagram)
    assert disjoint_union(TREFOIL, diagram).incoming_over[-3:] == positions


@pytest.mark.parametrize("positions", [(1, 3, 3), (3, 1, 3)])
def test_join_and_sublink_preserve_explicit_orientation(positions):
    diagram = LinkDiagram(
        [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)],
        incoming_over=positions,
    )

    for edge in range(1, 7):
        joined = join(diagram, TREFOIL, edge, 1)
        assert joined.is_valid()
        assert joined.incoming_over[:3] == positions
        assert to_graph(joined).to_diagram().identical(joined)

    union = disjoint_union(diagram, UNKNOT)
    assert union.sublink(0, 1) == diagram


@pytest.mark.parametrize(
    "diagram",
    [
        TREFOIL,
        HOPF_LINK,
        LinkDiagram([(3, 1, 4, 2), (4, 1, 3, 2)], incoming_over=(3, 1)),
    ],
)
def test_reverse_reverses_directed_graph_edges(diagram):
    original = to_graph(diagram)
    reversed_diagram = reverse(diagram)
    reversed_graph = to_graph(reversed_diagram)
    relabel = {
        edge: component[-index % len(component)]
        for component in diagram.components_edges
        for index, edge in enumerate(component)
    }
    reversed_edges = {edge.label: edge.incidence for edge in reversed_graph.edges}

    for edge in original.edges:
        assert reversed_edges[relabel[edge.label]] == edge.incidence[::-1]
    assert get_writhe(reversed_diagram) == get_writhe(diagram)
    assert jones(reversed_diagram) == jones(diagram)
