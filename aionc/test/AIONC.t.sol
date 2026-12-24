// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "forge-std/Test.sol";
import "../contracts/AIONC.sol";

contract AIONCTest is Test {
    AIONC token;
    address founder = address(0xA11CE);
    address miner = address(0xB0B);
    address other = address(0xCAFE);
    bytes32 constant HASH = keccak256("registry");
    uint256 constant GENESIS = 5261000000;

    function setUp() public {
        vm.warp(1_800_000_000);
        vm.roll(1000);
        token = new AIONC(founder, GENESIS, HASH);
    }

    /// Real search: about 4 million attempts at the easiest target.
    function _search(address to) internal view returns (uint256 nonce) {
        bytes32 c = token.challenge();
        uint256 t = token.target();
        assembly ("memory-safe") {
            let p := mload(0x40)
            mstore(p, c)
            mstore(add(p, 32), to)
            for {} 1 { nonce := add(nonce, 1) } {
                mstore(add(p, 64), nonce)
                if iszero(gt(keccak256(p, 96), t)) { break }
            }
        }
    }

    function testGenesisMatchesRegistry() public view {
        assertEq(token.decimals(), 8);
        assertEq(token.totalSupply(), GENESIS);
        assertEq(token.issued(), GENESIS);
        assertEq(token.balanceOf(founder), GENESIS);
        assertEq(token.reward(), 5e8);
    }

    function testGenesisIsLimitedAndNeedsFingerprint() public {
        vm.expectRevert(AIONC.InvalidGenesis.selector);
        new AIONC(founder, 100e8 + 1, HASH);
        vm.expectRevert(AIONC.InvalidGenesis.selector);
        new AIONC(founder, GENESIS, bytes32(0));
    }

    /// One real proof, sent by someone else, checked against every rule around it.
    function testRealProof() public {
        uint256 nonce = _search(miner);
        vm.warp(block.timestamp + 59);
        vm.expectRevert(AIONC.TooSoon.selector);
        token.mine(miner, nonce);
        vm.warp(block.timestamp + 1);
        vm.expectRevert(AIONC.InvalidProof.selector);
        token.mine(other, nonce);

        bytes32 used = token.challenge();
        vm.prank(other);
        assertEq(token.mine(miner, nonce), 5e8);
        assertEq(token.balanceOf(miner), 5e8);
        assertEq(token.balanceOf(other), 0);
        assertEq(token.totalSupply(), GENESIS + 5e8);
        assertEq(token.solutions(), 1);
        assertTrue(token.challenge() != used);
        // A solution after one minute instead of ten makes the next one harder.
        assertEq(token.target(), token.EASIEST_TARGET() / 9600 * 9060);

        vm.warp(block.timestamp + 60);
        vm.expectRevert(AIONC.InvalidProof.selector);
        token.mine(miner, nonce);
    }

    function testIdleDaysEaseTheTarget() public {
        MiningHarness h = new MiningHarness(founder, GENESIS, HASH);
        h.setTarget(1 << 200);
        vm.warp(block.timestamp + 1 days - 1);
        assertEq(h.target(), 1 << 200);
        vm.warp(block.timestamp + 1);
        assertEq(h.target(), 1 << 201);
        vm.warp(block.timestamp + 9 days);
        assertEq(h.target(), 1 << 210);
        vm.warp(block.timestamp + 10_000 days);
        assertEq(h.target(), h.EASIEST_TARGET());
    }

    /// The whole life of the token, with the counters moved forward and proofs always valid.
    function testRewardsHalveAndNeverPassTheMaximum() public {
        MiningHarness h = new MiningHarness(founder, 100e8, HASH);
        uint256 total = 100e8;
        for (uint256 era; ; era++) {
            uint256 each = uint256(5e8) >> era;
            if (each == 0) break;
            h.setProgress(era * 100_000, total);
            uint256 left = h.MAX_SUPPLY() - total;
            assertEq(h.reward(), each < left ? each : left);
            uint256 mined = each * 100_000;
            total += mined < left ? mined : left;
        }
        assertLe(total, h.MAX_SUPPLY());
        h.setProgress(0, h.MAX_SUPPLY() - 1);
        assertEq(h.reward(), 1);
        h.setProgress(0, h.MAX_SUPPLY());
        assertEq(h.reward(), 0);
        vm.warp(block.timestamp + 1 hours);
        vm.expectRevert(AIONC.MiningFinished.selector);
        h.mine(miner, 0);
    }

    function testBurnedUnitsAreNotIssuedAgain() public {
        vm.prank(founder);
        token.burn(2e8);
        assertEq(token.totalSupply(), GENESIS - 2e8);
        assertEq(token.issued(), GENESIS);
    }

    function testFuzzTransferTakesNoFee(uint256 amount) public {
        amount = bound(amount, 0, GENESIS);
        vm.prank(founder);
        assertTrue(token.transfer(other, amount));
        assertEq(token.balanceOf(other), amount);
        assertEq(token.balanceOf(founder), GENESIS - amount);
        assertEq(token.totalSupply(), GENESIS);
    }

    function testFuzzTargetStaysInRange(uint256 start, uint256 elapsed) public {
        MiningHarness h = new MiningHarness(founder, GENESIS, HASH);
        start = bound(start, h.HARDEST_TARGET(), h.EASIEST_TARGET());
        elapsed = bound(elapsed, 60, 3650 days);
        uint256 next = h.next(start, elapsed);
        assertGe(next, h.HARDEST_TARGET());
        assertLe(next, h.EASIEST_TARGET());
        if (elapsed < 600) assertLe(next, start);
        if (elapsed >= 700 && start < h.EASIEST_TARGET() && start > 1 << 40) assertGt(next, start);
    }

    /// A miner with constant power ends up at one solution every ten minutes, on average.
    function testDifficultySettlesAtTenMinutes() public {
        MiningHarness h = new MiningHarness(founder, GENESIS, HASH);
        uint256 t = h.EASIEST_TARGET();
        uint256 rate = 20_000_000;
        uint256 spent;
        for (uint256 i; i < 600; i++) {
            uint256 perSolution = type(uint256).max / t / rate;
            uint256 elapsed = perSolution < 60 ? 60 : perSolution;
            if (i >= 300) spent += elapsed;
            t = h.next(t, elapsed);
        }
        assertApproxEqAbs(spent / 300, 600, 10);
    }
}

/// Opens the private steps of the contract to the tests.
contract MiningHarness is AIONC {
    constructor(address f, uint256 u, bytes32 h) AIONC(f, u, h) {}
    function setTarget(uint256 t) external { _target = t; }
    function setProgress(uint256 s, uint256 i) external { solutions = s; issued = i; }
    function next(uint256 t, uint256 elapsed) external pure returns (uint256) { return _next(t, elapsed); }
}
