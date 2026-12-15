"""Unit tests for Item and Order identity and merging.

These import only the domain models, so they run without any LLM or graph
dependencies.
"""

from orchestrator.enums import CategoryName, Size
from orchestrator.models import Item, Modifier, Order


def _coffee(size: Size, quantity: int = 1, modifiers=None) -> Item:
    return Item(
        item_id="premium-roast-coffee",
        name="Premium Roast Coffee",
        category_name=CategoryName.COFFEE_TEA,
        default_size=Size.SMALL,
        size=size,
        quantity=quantity,
        modifiers=modifiers or [],
    )


class TestItemIdentity:
    def test_same_item_different_size_is_not_equal(self):
        assert _coffee(Size.SMALL) != _coffee(Size.LARGE)

    def test_same_item_different_size_hashes_differently(self):
        assert len({_coffee(Size.SMALL), _coffee(Size.LARGE)}) == 2

    def test_same_item_same_size_different_quantity_is_equal(self):
        assert _coffee(Size.SMALL, quantity=1) == _coffee(Size.SMALL, quantity=3)
        assert hash(_coffee(Size.SMALL, quantity=1)) == hash(
            _coffee(Size.SMALL, quantity=3)
        )

    def test_modifier_order_does_not_matter(self):
        cream = Modifier(modifier_id="cream", name="Cream")
        sugar = Modifier(modifier_id="sugar", name="Sugar")
        assert _coffee(Size.SMALL, modifiers=[cream, sugar]) == _coffee(
            Size.SMALL, modifiers=[sugar, cream]
        )

    def test_adding_different_sizes_is_not_supported(self):
        assert _coffee(Size.SMALL).__add__(_coffee(Size.LARGE)) is NotImplemented


class TestOrderMerging:
    def test_two_sizes_of_one_item_stay_separate_lines(self):
        """Regression: a small then a large coffee used to become 2 smalls."""
        order = Order() + _coffee(Size.SMALL) + _coffee(Size.LARGE)

        assert len(order.items) == 2
        assert [(i.size, i.quantity) for i in order.items] == [
            (Size.SMALL, 1),
            (Size.LARGE, 1),
        ]

    def test_same_size_merges_quantity(self):
        order = Order() + _coffee(Size.LARGE) + _coffee(Size.LARGE, quantity=2)

        assert len(order.items) == 1
        assert order.items[0].size == Size.LARGE
        assert order.items[0].quantity == 3

    def test_merge_targets_the_matching_size(self):
        order = (
            Order()
            + _coffee(Size.SMALL)
            + _coffee(Size.LARGE)
            + _coffee(Size.LARGE, quantity=2)
        )

        assert [(i.size, i.quantity) for i in order.items] == [
            (Size.SMALL, 1),
            (Size.LARGE, 3),
        ]

    def test_default_size_counts_as_that_size(self):
        """An item with no size takes default_size, so it merges with that size."""
        no_size = Item(
            item_id="premium-roast-coffee",
            name="Premium Roast Coffee",
            category_name=CategoryName.COFFEE_TEA,
            default_size=Size.SMALL,
        )
        order = Order() + no_size + _coffee(Size.SMALL)

        assert len(order.items) == 1
        assert order.items[0].quantity == 2
