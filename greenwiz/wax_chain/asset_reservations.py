"""Track NFTs picked for a send so the periodic cache refresh cannot hand them out twice."""

from collections.abc import Callable, Iterable
from time import monotonic

from utils.util import WaxNFT


class AssetReservations:
    """Asset ids held back from the drop cache while a send is in flight.

    A reservation ends when the asset leaves the bot account (the send landed) or after
    ``ttl_seconds`` (the send most likely failed, so the asset can be offered again).
    """

    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = monotonic) -> None:
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._reserved: dict[int, float] = {}

    def reserve(self, asset_ids: Iterable[int]) -> None:
        """Hold back the given asset ids, starting now."""
        now = self._clock()
        for asset_id in asset_ids:
            self._reserved[asset_id] = now

    def is_reserved(self, asset_id: int) -> bool:
        """Return whether an asset id is held back."""
        reserved_at = self._reserved.get(asset_id)
        return reserved_at is not None and self._clock() - reserved_at < self.ttl_seconds

    def available(self, assets: list[WaxNFT]) -> list[WaxNFT]:
        """Return the on-chain assets that are free to send, given a full fresh account listing.

        Reservations for assets no longer on chain, or past their ttl, are dropped.
        """
        on_chain = {asset.asset_id for asset in assets}
        self._reserved = {
            asset_id: reserved_at
            for asset_id, reserved_at in self._reserved.items()
            if asset_id in on_chain and self.is_reserved(asset_id)
        }
        return [asset for asset in assets if asset.asset_id not in self._reserved]
