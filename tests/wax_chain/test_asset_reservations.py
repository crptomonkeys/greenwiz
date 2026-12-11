import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "greenwiz"))

from utils.util import WaxNFT
from wax_chain.asset_reservations import AssetReservations


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def nfts(*asset_ids: int) -> list[WaxNFT]:
    return [WaxNFT(asset_id=asset_id, ipfs_hash="") for asset_id in asset_ids]


def test_reserved_asset_still_on_chain_is_not_available() -> None:
    reservations = AssetReservations(ttl_seconds=60, clock=FakeClock())
    reservations.reserve([2])

    available = reservations.available(nfts(1, 2, 3))

    assert [asset.asset_id for asset in available] == [1, 3]
    assert reservations.is_reserved(2)


def test_reservation_ends_once_asset_leaves_the_account() -> None:
    reservations = AssetReservations(ttl_seconds=60, clock=FakeClock())
    reservations.reserve([2])

    reservations.available(nfts(1, 3))

    assert not reservations.is_reserved(2)


def test_reservation_expires_so_failed_sends_return_to_the_pool() -> None:
    clock = FakeClock()
    reservations = AssetReservations(ttl_seconds=60, clock=clock)
    reservations.reserve([2])

    clock.now += 61
    available = reservations.available(nfts(1, 2))

    assert [asset.asset_id for asset in available] == [1, 2]
