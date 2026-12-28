from tests.__init__ import *


def test_trefoil_bracket():
    assert kauffman_bracket(knot(3, 1)) == Polynomial({5: -1, -3: -1, -7: 1})


def test_figure8_bracket():
    assert kauffman_bracket(knot(4, 1)) == Polynomial(
        {-8: 1, -4: -1, 0: 1, 4: -1, 8: 1}
    )


def test_two_component_unlink_bracket():
    unlink = LinkDiagram([(1, 2, 2, 1), (3, 4, 4, 3)])

    assert kauffman_bracket(unlink) == Polynomial({4: -1, 8: -1})


@pytest.mark.parametrize("first", [UNKNOT, LinkDiagram([(1, 1, 2, 2)])])
@pytest.mark.parametrize("second", [UNKNOT, LinkDiagram([(1, 2, 2, 1)])])
def test_split_unlink_writhe_and_jones_are_consistent(first, second):
    unlink = disjoint_union(first, second)

    assert get_writhe(unlink) == get_writhe(first) + get_writhe(second)
    assert jones(unlink) == Polynomial({-0.5: -1, 0.5: -1})
    for move in get_moves(unlink):
        if move.kind in (
            MoveKind.LEFT_POSITIVE_TWIST, MoveKind.LEFT_NEGATIVE_TWIST,
            MoveKind.RIGHT_POSITIVE_TWIST, MoveKind.RIGHT_NEGATIVE_TWIST,
        ):
            assert jones(apply_move(unlink, move)) == jones(unlink)


def test_link_properties_reject_an_empty_pd_code():
    with pytest.raises(ValueError):
        kauffman_bracket(LinkDiagram([]))


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_crossingless_unlink_bracket(count):
    diagram = LinkDiagram([], crossingless_components=count)
    delta = Polynomial({2: -1, -2: -1})

    assert kauffman_bracket(diagram) == delta ** (count - 1)
    assert get_writhe(diagram) == 0


@pytest.mark.parametrize("count", [1, 2, 3])
def test_crossingless_circles_multiply_existing_bracket(count):
    diagram = disjoint_union(TREFOIL, LinkDiagram([], crossingless_components=count))
    delta = Polynomial({2: -1, -2: -1})

    assert kauffman_bracket(diagram) == kauffman_bracket(TREFOIL) * delta ** count
    assert get_writhe(diagram) == get_writhe(TREFOIL)


def test_trefoil_preserve_poke():
    assert kauffman_bracket(knot(3, 1)) == kauffman_bracket(poke(knot(3, 1), 1, 4))
    assert kauffman_bracket(knot(3, 1)) == kauffman_bracket(poke(knot(3, 1), 2, 5))
    assert kauffman_bracket(knot(3, 1)) == kauffman_bracket(poke(knot(3, 1), 3, 6))


def test_figure8_preserve_poke():
    assert kauffman_bracket(knot(4, 1)) == kauffman_bracket(poke(knot(4, 1), 1, 4))
    assert kauffman_bracket(knot(4, 1)) == kauffman_bracket(poke(knot(4, 1), 3, 8))
    assert kauffman_bracket(knot(4, 1)) == kauffman_bracket(poke(knot(4, 1), 2, 5))
