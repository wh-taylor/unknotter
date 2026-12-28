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
