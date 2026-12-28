from tests.__init__ import *
import random
import unknotter.reidemeister as reidemeister


def test_moves_are_deterministic_and_transitions_apply_them():
    diagram = knot(3, 1)

    moves = get_moves(diagram)
    diagram_transitions = list(transitions(diagram))

    assert moves
    assert moves == get_moves(diagram)
    assert len(moves) == len(set(moves))
    assert [move for move, _ in diagram_transitions] == moves
    assert all(next_diagram.is_valid() for _, next_diagram in diagram_transitions)
    assert all(
        apply_move(diagram, move) == next_diagram
        for move, next_diagram in diagram_transitions
    )


def test_move_rejects_invalid_shape():
    with pytest.raises(ValueError, match="requires 2 edge"):
        Move(MoveKind.POKE, (1,))

    with pytest.raises(ValueError, match="distinct edges"):
        Move(MoveKind.POKE, (1, 1))


def test_moves_and_move_kinds_have_readable_representations():
    poke = Move(MoveKind.POKE, (2, 5))
    twist = Move(MoveKind.LEFT_POSITIVE_TWIST, (3,))

    assert str(MoveKind.LEFT_POSITIVE_TWIST) == "LeftPositiveTwist"
    assert repr(MoveKind.LEFT_POSITIVE_TWIST) == "LeftPositiveTwist"
    assert str(poke) == "Move(Poke, (2, 5))"
    assert repr(poke) == "Move(Poke, (2, 5))"
    assert str(twist) == "Move(LeftPositiveTwist, (3,))"


def test_apply_move_rejects_invalid_diagram_and_out_of_range_edges():
    with pytest.raises(ValueError, match="invalid diagram"):
        apply_move(LinkDiagram([1, 1, 1, 1]), Move(MoveKind.UNTWIST, (1,)))

    with pytest.raises(ValueError, match="belong to the diagram"):
        apply_move(TREFOIL, Move(MoveKind.UNTWIST, (7,)))


def test_random_walk_accepts_a_reproducible_generator():
    first = randomeister(TREFOIL, 5, beta=1, rng=random.Random(42))
    second = randomeister(TREFOIL, 5, beta=1, rng=random.Random(42))

    assert [diagram.pd_code for diagram in first] == [
        diagram.pd_code for diagram in second
    ]


@pytest.mark.parametrize("positions", [(1, 3, 3), (3, 1, 3)])
def test_random_walk_accepts_ambiguous_component_orientations(positions):
    diagram = LinkDiagram(
        [(5, 1, 6, 2), (6, 1, 3, 2), (3, 5, 4, 4)],
        incoming_over=positions,
    )
    walk = randomeister(diagram, 8, beta=0.5, rng=random.Random(3))

    assert len(walk) == 9
    for result in walk:
        assert result.is_valid()
        assert to_graph(result).to_diagram().identical(result)


def test_random_move_propagates_unexpected_not_implemented_error(monkeypatch):
    class FirstChoice:
        def choices(self, population, weights=None):
            return [population[0]]

    def unsupported_move(diagram, edge):
        raise NotImplementedError("unexpected failure")

    monkeypatch.setattr(reidemeister, "left_positive_twist", unsupported_move)
    with pytest.raises(NotImplementedError, match="unexpected failure"):
        apply_random_move(TREFOIL, beta=1, rng=FirstChoice())


@pytest.mark.parametrize(
    "kind, expected_writhe",
    [
        (MoveKind.LEFT_POSITIVE_TWIST, 1),
        (MoveKind.LEFT_NEGATIVE_TWIST, -1),
        (MoveKind.RIGHT_POSITIVE_TWIST, 1),
        (MoveKind.RIGHT_NEGATIVE_TWIST, -1),
    ],
)
def test_crossingless_component_twist_and_inverse(kind, expected_writhe):
    diagram = disjoint_union(TREFOIL, UNLINK)
    move = Move(kind, (), component_index=1)

    assert move in get_moves(diagram)
    result = apply_move(diagram, move)
    assert result.n_components == diagram.n_components
    assert result.crossingless_components == 1
    assert get_writhe(result) == get_writhe(diagram) + expected_writhe
    assert jones(result) == jones(diagram)
    assert to_graph(result).to_diagram().identical(result)
    for edge in (7, 8):
        assert untwist(result, edge) == diagram


def test_crossingless_component_move_validates_target():
    with pytest.raises(ValueError, match="crossingless"):
        twist_crossingless(TREFOIL, 0, MoveKind.LEFT_POSITIVE_TWIST)
    with pytest.raises(ValueError, match="identify a component"):
        twist_crossingless(UNKNOT, 1, MoveKind.LEFT_POSITIVE_TWIST)
    with pytest.raises(ValueError, match="twist MoveKind"):
        twist_crossingless(UNKNOT, 0, MoveKind.POKE)
    with pytest.raises(ValueError, match="requires a twist"):
        Move(MoveKind.POKE, (), component_index=0)


def test_all_moves_preserve_crossingless_components_and_link_invariants():
    diagram = disjoint_union(TREFOIL, UNKNOT)
    for move in get_moves(diagram):
        result = apply_move(diagram, move)
        assert result.is_valid(), move
        assert result.n_components == diagram.n_components
        assert to_graph(result).to_diagram().identical(result)
        assert jones(result) == jones(diagram)


def test_random_walk_can_start_at_crossingless_unknot():
    walk = randomeister(UNKNOT, 6, beta=0.5, rng=random.Random(3))

    assert len(walk) == 7
    assert walk[1].n_crossings == 1
    assert all(diagram.is_valid() and diagram.n_components == 1 for diagram in walk)
    assert all(jones(diagram) == Polynomial({0: 1}) for diagram in walk)


def test_random_move_reports_empty_move_set():
    with pytest.raises(ValueError, match="no moves are available"):
        apply_random_move(EMPTY_LINK, beta=1)
