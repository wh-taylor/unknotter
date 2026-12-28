from tests.__init__ import *


def test_to_graph_encodes_the_six_tuple_and_pd_rotation_face_cycles():
    diagram = knot(3, 1)

    model = to_graph(diagram)

    assert model.n_crossings == 3
    assert model.n_edges == 6
    assert model.n_link_components == 1
    assert len(model.face_cycles) == 5
    assert tuple(model.to_pd_code()) == diagram.pd_code
    assert sum(crossing.writhe for crossing in model.vertices) == get_writhe(
        diagram
    )
    assert model.n_crossings - model.n_edges + len(model.face_cycles) == 2

    incidence = {edge.label: edge.incidence for edge in model.edges}
    successor = {edge.label: edge.successor for edge in model.edges}
    for edge, (_, target) in incidence.items():
        assert incidence[successor[edge]][0] == target
    for crossing in model.vertices:
        assert incidence[crossing.principal_edge][1] == crossing.index

    all_positions = {position for cycle in model.face_cycles for position in cycle}
    expected_positions = {
        (crossing.index, position)
        for crossing in model.vertices
        for position in range(4)
    }
    assert all_positions == expected_positions
    assert sum(len(cycle) for cycle in model.face_cycles) == 4 * model.n_crossings


def test_to_graph_keeps_link_components_and_crossing_incidence():
    hopf_link = LinkDiagram([(1, 4, 2, 3), (3, 2, 4, 1)])

    model = to_graph(hopf_link)

    assert model.n_link_components == 2
    assert model.projection_components == ((0, 1),)
    assert len(model.face_cycles) == 4
    assert tuple(model.to_pd_code()) == hopf_link.pd_code


def test_pd_rotation_face_cycles_support_both_crossing_signs():
    diagrams = (knot(3, 1), reflect(knot(3, 1)), knot(4, 1))
    models = tuple(to_graph(diagram) for diagram in diagrams)

    assert {
        crossing.writhe for model in models for crossing in model.vertices
    } == {-1, 1}
    for diagram, model in zip(diagrams, models, strict=True):
        assert tuple(model.to_pd_code()) == diagram.pd_code
        assert (
            model.n_crossings - model.n_edges + len(model.face_cycles)
            == 2 * len(model.projection_components)
        )

        edge_positions = {}
        for cycle in model.face_cycles:
            for crossing_position in cycle:
                vertex, position = crossing_position
                edge = diagram.pd_code[vertex][position]
                edge_positions.setdefault(edge, []).append(crossing_position)
        for cycle in model.face_cycles:
            wrapped_cycle = cycle[1:] + cycle[:1]
            for crossing_position, next_position in zip(
                cycle, wrapped_cycle, strict=True
            ):
                vertex, position = crossing_position
                edge = diagram.pd_code[vertex][position]
                opposite = next(
                    other
                    for other in edge_positions[edge]
                    if other != crossing_position
                )
                assert next_position == (opposite[0], (opposite[1] + 1) % 4)


def test_to_graph_checks_face_cycles_componentwise_for_split_projection():
    unlink = LinkDiagram([(1, 2, 2, 1), (3, 4, 4, 3)])

    model = to_graph(unlink)

    assert model.projection_components == ((0,), (1,))
    assert model.n_link_components == 2
    assert len(model.face_cycles) == 6
    assert (
        model.n_crossings - model.n_edges + len(model.face_cycles)
        == 2 * len(model.projection_components)
    )


@pytest.mark.parametrize(
    "diagram",
    [
        LinkDiagram([(1, 1, 2, 2)]),
        LinkDiagram([(1, 2, 2, 1)]),
        disjoint_union(LinkDiagram([(1, 1, 2, 2)]), UNKNOT),
        torus_link(2, 2),
    ],
)
def test_to_graph_orients_two_edge_components(diagram):
    model = to_graph(diagram)

    assert tuple(model.to_pd_code()) == diagram.pd_code
    assert sum(crossing.writhe for crossing in model.vertices) == get_writhe(diagram)


@pytest.mark.parametrize(
    "diagram, expected_writhe, expected_components",
    [
        (LinkDiagram([(1, 1, 2, 2)]), 1, 1),
        (LinkDiagram([(1, 2, 2, 1)]), -1, 1),
        (disjoint_union(LinkDiagram([(1, 1, 2, 2)]), LinkDiagram([(1, 2, 2, 1)])), 0, 2),
        (knot(3, 1), -3, 1),
        (knot(4, 1), 0, 1),
        (torus_link(2, 2), -2, 2),
    ],
)
def test_writhe_and_component_reference_values(diagram, expected_writhe, expected_components):
    # Cross-checked with Spherogram 2.4.1 using the same PD crossings.
    assert get_writhe(diagram) == expected_writhe
    assert to_graph(diagram).n_link_components == expected_components


@pytest.mark.parametrize("incoming_over", [(1, 3), (3, 1)])
def test_ambiguous_two_edge_component_has_explicit_orientation(incoming_over):
    diagram = LinkDiagram(
        [(3, 1, 4, 2), (4, 1, 3, 2)],
        incoming_over=incoming_over,
    )

    assert diagram.is_valid()
    graph = to_graph(diagram)
    assert graph.to_diagram().identical(diagram)
    assert graph.to_diagram().incoming_over == incoming_over
    assert sum(crossing.writhe for crossing in graph.vertices) == get_writhe(diagram)
    assert jones(diagram) == Polynomial({-0.5: -1, 0.5: -1})


def test_ambiguous_pd_code_has_a_deterministic_default_orientation():
    crossings = [(3, 1, 4, 2), (4, 1, 3, 2)]
    first = LinkDiagram(crossings)
    second = LinkDiagram(crossings)

    assert first.incoming_over == second.incoming_over == (1, 3)
    assert to_graph(first).to_diagram().identical(first)


def test_ambiguous_orientations_reverse_directed_edges():
    crossings = [(3, 1, 4, 2), (4, 1, 3, 2)]
    first = to_graph(LinkDiagram(crossings, incoming_over=(1, 3)))
    second = to_graph(LinkDiagram(crossings, incoming_over=(3, 1)))

    first_edges = {edge.label: edge.incidence for edge in first.edges}
    second_edges = {edge.label: edge.incidence for edge in second.edges}
    for label in (1, 2):
        assert second_edges[label] == first_edges[label][::-1]
    for label in (3, 4):
        assert second_edges[label] == first_edges[label]


@pytest.mark.parametrize("base", [EMPTY_LINK, TREFOIL])
@pytest.mark.parametrize("count", [0, 1, 3])
def test_graph_round_trip_preserves_crossingless_components(base, count):
    diagram = LinkDiagram(
        base.pd_code, incoming_over=base.incoming_over, crossingless_components=count
    )
    graph = to_graph(diagram)

    assert graph.crossingless_components == count
    assert graph.n_link_components == diagram.n_components
    assert graph.to_diagram().identical(diagram)
    assert len(graph.vertices) == base.n_crossings
    assert tuple(graph.to_pd_code()) == diagram.pd_code


def test_to_graph_rejects_non_spherical_crossing_rotations():
    non_planar = LinkDiagram(
        [(2, 6, 3, 1), (1, 5, 2, 6), (3, 4, 4, 5)]
    )

    assert non_planar.is_valid()
    with pytest.raises(ValueError, match="spherical planar"):
        to_graph(non_planar)


def test_to_graph_rejects_invalid_diagrams():
    # Empty PD codes are not valid LinkDiagram instances.
    with pytest.raises(ValueError, match="invalid"):
        to_graph(LinkDiagram([1, 1, 1, 1]))
