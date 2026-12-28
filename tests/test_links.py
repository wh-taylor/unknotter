from tests.__init__ import *


HOPF_LINK = LinkDiagram(
    [
        (1, 4, 2, 3),
        (3, 2, 4, 1),
        (5, 6, 6, 5),
    ]
)


def assert_edge_cycles_are_traversable(diagram):
    for edge in range(1, 2 * len(diagram.pd_code) + 1):
        diagram._get_forth_index(edge)


@pytest.mark.parametrize(
    "move",
    [
        left_positive_twist,
        left_negative_twist,
        right_positive_twist,
        right_negative_twist,
    ],
)
@pytest.mark.parametrize("edge", range(1, 7))
def test_twists_preserve_link_components_and_can_be_undone(move, edge):
    twisted = move(HOPF_LINK, edge)

    assert twisted.is_valid()
    assert twisted.n_components == 3
    assert_edge_cycles_are_traversable(twisted)
    assert any(
        untwist(twisted, candidate) == HOPF_LINK
        for candidate in get_untwistables(twisted)
    )


@pytest.mark.parametrize("under_edge, over_edge", get_pokables(HOPF_LINK))
def test_pokes_between_link_components_preserve_components_and_can_be_undone(
    under_edge, over_edge
):
    poked = poke(HOPF_LINK, under_edge, over_edge)

    assert poked.is_valid()
    assert poked.n_components == 3
    assert_edge_cycles_are_traversable(poked)
    assert any(
        unpoke(poked, *candidate) == HOPF_LINK for candidate in get_unpokables(poked)
    )


def test_slides_preserve_components_using_single_crossing_unknots():
    diagram = LinkDiagram(
        [
            (8, 1, 9, 2),
            (2, 9, 3, 10),
            (3, 11, 4, 10),
            (7, 5, 8, 4),
            (12, 6, 1, 5),
            (6, 12, 7, 11),
            (13, 14, 14, 13),
        ]
    )

    slid = slide(diagram, 1, 5, 8)

    assert slid.is_valid()
    assert slid.n_components == 2
    assert_edge_cycles_are_traversable(slid)

    for move in get_moves(diagram):
        if move.kind not in (MoveKind.SLIDE, MoveKind.UNPOKE, MoveKind.UNTWIST):
            continue
        result = apply_move(diagram, move)
        assert tuple(to_graph(result).to_pd_code()) == result.pd_code
        assert result.n_components == diagram.n_components
        assert jones(result) == jones(diagram)


def test_infinity_unknots_can_be_untwisted_to_a_crossingless_circle():
    for pd_code in (
        [(1, 2, 2, 1)],
        [(2, 2, 1, 1)],
        [(1, 1, 2, 2)],
    ):
        diagram = LinkDiagram(pd_code)
        assert get_untwistables(diagram)
        for edge in get_untwistables(diagram):
            assert untwist(diagram, edge) == UNKNOT


def test_one_crossing_unknot_untwist_removes_its_crossing():
    unknot = LinkDiagram([(1, 2, 2, 1)])

    for edge in (1, 2):
        simplified = untwist(unknot, edge)
        assert simplified.is_valid()
        assert simplified.n_components == 1
        assert simplified == UNKNOT


@pytest.mark.parametrize("positions", [(1, 3, 3), (3, 1, 3)])
@pytest.mark.parametrize(
    "move",
    [left_positive_twist, left_negative_twist, right_positive_twist, right_negative_twist],
)
def test_twists_preserve_explicit_component_orientation(positions, move):
    diagram = LinkDiagram(
        [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)],
        incoming_over=positions,
    )

    for edge in get_twistables(diagram):
        result = move(diagram, edge)
        assert result.incoming_over[:3] == positions
        assert to_graph(result).to_diagram().identical(result)
        assert any(untwist(result, candidate) == diagram for candidate in get_untwistables(result))


@pytest.mark.parametrize("positions", [(1, 3, 3), (3, 1, 3)])
def test_pokes_preserve_explicit_component_orientation(positions):
    diagram = LinkDiagram(
        [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)],
        incoming_over=positions,
    )

    for under, over in get_pokables(diagram):
        result = poke(diagram, under, over)
        assert result.incoming_over[:3] == positions
        assert to_graph(result).to_diagram().identical(result)
        assert any(unpoke(result, *candidate) == diagram for candidate in get_unpokables(result))


@pytest.mark.parametrize("positions", [None, (1, 3), (3, 1)])
@pytest.mark.parametrize("with_remaining_crossing", [False, True])
def test_unpoke_restores_valid_crossingless_components(positions, with_remaining_crossing):
    diagram = LinkDiagram([(3, 1, 4, 2), (4, 1, 3, 2)], incoming_over=positions)
    if with_remaining_crossing:
        diagram = disjoint_union(diagram, TREFOIL)

    result = unpoke(diagram, 1, 3)

    assert result.is_valid()
    assert result.n_components == diagram.n_components
    assert result.crossingless_components == 2
    assert to_graph(result).to_diagram().identical(result)
    assert jones(result) == jones(diagram)


@pytest.mark.parametrize(
    "crossings, positions",
    [
        ([(3, 1, 4, 2), (4, 1, 3, 2)], (1, 3)),
        ([(3, 1, 4, 2), (4, 1, 3, 2)], (3, 1)),
        ([(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)], (1, 3, 3)),
        ([(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)], (3, 1, 3)),
    ],
)
def test_all_moves_support_ambiguous_component_orientations(crossings, positions):
    diagram = LinkDiagram(crossings, incoming_over=positions)
    original_jones = jones(diagram)

    for move in get_moves(diagram):
        result = apply_move(diagram, move)
        assert result.is_valid(), move
        assert result.n_components == diagram.n_components
        assert to_graph(result).to_diagram().identical(result)
        assert jones(result) == original_jones


@pytest.mark.parametrize("positions", [(1, 3), (3, 1)])
def test_slide_preserves_untouched_ambiguous_component(positions):
    slidable = LinkDiagram(
        [
            (8, 1, 9, 2), (2, 9, 3, 10), (3, 11, 4, 10),
            (7, 5, 8, 4), (12, 6, 1, 5), (6, 12, 7, 11),
            (13, 14, 14, 13),
        ]
    )
    ambiguous = LinkDiagram([(3, 1, 4, 2), (4, 1, 3, 2)], incoming_over=positions)
    diagram = disjoint_union(slidable, ambiguous)

    result = slide(diagram, 1, 5, 8)
    assert result.incoming_over[-2:] == positions
    assert to_graph(result).to_diagram().identical(result)
