from tests.__init__ import *


def test_diagram_equality_with_non_diagram_objects():
    diagram = LinkDiagram([(1, 2, 2, 1)])

    assert diagram != None
    assert diagram != object()


def test_diagram_validity():
    assert LinkDiagram([(1, 2, 2, 1)]).is_valid()
    assert not LinkDiagram([1, 1, 1, 1]).is_valid()
    assert not LinkDiagram([(1, 2, 2, 3)]).is_valid()
    assert not LinkDiagram([(1, 2, 2)]).is_valid()


def test_link_components_are_derived_from_pd_code():
    hopf_link = LinkDiagram([(1, 4, 2, 3), (3, 2, 4, 1)])

    assert hopf_link.is_valid()
    assert hopf_link.n_components == 2
    assert hopf_link.components_edges == ((1, 2), (3, 4))


def test_unlink_components_use_single_crossing_unknot_forms():
    unlink = LinkDiagram([(1, 2, 2, 1), (3, 4, 4, 3)])

    assert unlink.is_valid()
    assert unlink.n_components == 2
    assert unlink.components_edges == ((1, 2), (3, 4))
    assert reverse(unlink).n_components == 2
    assert reflect(unlink).n_components == 2


def test_pd_code_and_orientation_are_immutable_copies():
    crossings = [[3, 1, 4, 2], [4, 1, 3, 2]]
    positions = [1, 3]
    diagram = LinkDiagram(crossings, incoming_over=positions)

    crossings[0][0] = 99
    positions[0] = 3
    assert diagram.pd_code == ((3, 1, 4, 2), (4, 1, 3, 2))
    assert diagram.incoming_over == (1, 3)
    with pytest.raises(TypeError):
        diagram.pd_code[0] = (1, 2, 3, 4)
    with pytest.raises(TypeError):
        diagram.incoming_over[0] = 3


@pytest.mark.parametrize("positions", [(1,), (1, 2), (1, True), (1, 3, 1)])
def test_incoming_over_rejects_invalid_shape_or_position(positions):
    with pytest.raises(ValueError, match="incoming_over"):
        LinkDiagram([(3, 1, 4, 2), (4, 1, 3, 2)], incoming_over=positions)


def test_inconsistent_incoming_over_is_not_a_valid_diagram():
    diagram = LinkDiagram(
        [(3, 1, 4, 2), (4, 1, 3, 2)],
        incoming_over=(1, 1),
    )

    assert not diagram.is_valid()
    with pytest.raises(ValueError, match="invalid"):
        to_graph(diagram)


def test_unresolvable_implicit_orientation_is_not_a_valid_diagram():
    diagram = LinkDiagram([(1, 1, 2, 3), (3, 4, 2, 4)])

    assert not diagram.is_valid()
    with pytest.raises(ValueError):
        _ = diagram.incoming_over


def test_missing_incoming_edge_reports_value_error():
    with pytest.raises(ValueError, match="edge 3 has no incoming"):
        LinkDiagram([(1, 2, 2, 1)])._get_forth_index(3)


@pytest.mark.parametrize("count", [-1, 1.5, True, "1"])
def test_crossingless_component_count_must_be_nonnegative_integer(count):
    with pytest.raises(ValueError, match="crossingless_components"):
        LinkDiagram([], crossingless_components=count)


def test_crossingless_components_are_distinct_from_empty_link():
    empty = LinkDiagram([])
    circle = LinkDiagram([], crossingless_components=1)
    unlink = LinkDiagram([], crossingless_components=2)

    assert circle == UNKNOT and circle != empty and circle != unlink
    assert len({empty, circle, unlink}) == 3
    assert circle.is_valid() and circle.n_components == 1
    assert circle.components_edges == ((),)
    assert circle.components == (UNKNOT,)
    assert bool(circle) and not bool(empty)
    assert eval(repr(circle), {"LinkDiagram": LinkDiagram}).identical(circle)
    with pytest.raises(AttributeError):
        circle.crossingless_components = 2


def test_crossingless_components_survive_sublinks_shifts_and_normalization():
    diagram = LinkDiagram(
        TREFOIL.pd_code, incoming_over=TREFOIL.incoming_over, crossingless_components=2
    )

    assert diagram.components_edges[-2:] == ((), ())
    assert diagram.n_components == 3
    assert diagram.components == (TREFOIL, UNKNOT, UNKNOT)
    assert diagram.sublink(0) == TREFOIL
    assert diagram.sublink(1) == UNKNOT
    assert diagram.sublink(1, 2) == UNLINK
    assert diagram.sublink(0, 2) == disjoint_union(TREFOIL, UNKNOT)
    assert diagram.shift(1).crossingless_components == 2
    assert diagram.normalize().crossingless_components == 2
    assert diagram == diagram.shift(1)
    assert hash(diagram) == hash(diagram.shift(1))


def test_oriented_diagram_equality_survives_relabeling_and_row_order():
    crossings = [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)]
    first = LinkDiagram(crossings, incoming_over=(1, 3, 3))
    reordered = LinkDiagram(
        [crossings[1], crossings[0], crossings[2]], incoming_over=(3, 1, 3)
    )
    opposite = LinkDiagram(crossings, incoming_over=(3, 1, 3))

    assert first == reordered == first.shift(1)
    assert hash(first) == hash(reordered) == hash(first.shift(1))
    assert first != opposite
    assert not first.identical(opposite)
