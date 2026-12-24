// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "forge-std/Test.sol";
import "../contracts/AIONC.sol";

contract AIONCTest is Test {
    AIONC token;
    address owner = address(0xA11CE);
    address other = address(0xB0B);
    bytes32 constant HASH = keccak256("registry");

    function setUp() public {
        vm.warp(1_800_000_000);
        token = new AIONC(owner);
    }

    function testGenesisMatchesRegistry() public view {
        assertEq(token.decimals(), 8);
        assertEq(token.totalSupply(), 50e8);
        assertEq(token.balanceOf(owner), 50e8);
    }

    function testSettleIssuesOnlyTheDifference() public {
        vm.expectEmit(address(token));
        emit AIONC.Settled(5254000000, 254000000, HASH);
        vm.prank(owner);
        token.settle(5254000000, HASH);
        assertEq(token.totalSupply(), 5254000000);
        assertEq(token.balanceOf(owner), 5254000000);
    }

    function testOnlyOwnerSettles() public {
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, other));
        vm.prank(other);
        token.settle(51e8, HASH);
    }

    function testSameTotalCannotBeSettledTwice() public {
        vm.startPrank(owner);
        token.settle(51e8, HASH);
        vm.warp(block.timestamp + 1 days);
        vm.expectRevert(AIONC.NothingToSettle.selector);
        token.settle(51e8, HASH);
        vm.expectRevert(AIONC.NothingToSettle.selector);
        token.settle(50e8, HASH);
        vm.stopPrank();
    }

    function testSettlementLimitAndInterval() public {
        vm.startPrank(owner);
        vm.expectRevert(AIONC.SettlementTooLarge.selector);
        token.settle(1050e8 + 1, HASH);
        token.settle(1050e8, HASH);
        vm.warp(block.timestamp + 1 days - 1);
        vm.expectRevert(AIONC.SettlementTooSoon.selector);
        token.settle(1051e8, HASH);
        vm.warp(block.timestamp + 1);
        token.settle(1051e8, HASH);
        vm.stopPrank();
    }

    function testSettleNeedsRegistryHash() public {
        vm.expectRevert(AIONC.MissingRegistryHash.selector);
        vm.prank(owner);
        token.settle(51e8, bytes32(0));
    }

    function testMaxSupplyHoldsAcrossAllSettlements() public {
        uint256 max = token.MAX_SUPPLY();
        uint256 step = token.MAX_SETTLEMENT();
        vm.startPrank(owner);
        while (token.totalSupply() + step <= max) {
            token.settle(token.totalSupply() + step, HASH);
            vm.warp(block.timestamp + 1 days);
        }
        vm.expectRevert(AIONC.MaxSupplyExceeded.selector);
        token.settle(max + 1, HASH);
        token.settle(max, HASH);
        vm.warp(block.timestamp + 1 days);
        vm.expectRevert(AIONC.MaxSupplyExceeded.selector);
        token.settle(max + 1, HASH);
        vm.stopPrank();
        assertEq(token.totalSupply(), max);
    }

    function testFuzzSettleKeepsLimits(uint256 cumulative) public {
        cumulative = bound(cumulative, 0, 2_000e8);
        uint256 before = token.totalSupply();
        vm.prank(owner);
        try token.settle(cumulative, HASH) {
            assertEq(token.totalSupply(), cumulative);
            assertLe(cumulative - before, token.MAX_SETTLEMENT());
        } catch {
            assertEq(token.totalSupply(), before);
        }
    }

    function testFuzzTransferTakesNoFee(uint256 amount) public {
        amount = bound(amount, 0, 50e8);
        vm.prank(owner);
        assertTrue(token.transfer(other, amount));
        assertEq(token.balanceOf(other), amount);
        assertEq(token.balanceOf(owner), 50e8 - amount);
        assertEq(token.totalSupply(), 50e8);
    }

    function testApprovedSpenderLimits() public {
        vm.prank(owner);
        token.approve(other, 3e8);
        vm.startPrank(other);
        token.transferFrom(owner, other, 2e8);
        vm.expectRevert();
        token.transferFrom(owner, other, 2e8);
        vm.stopPrank();
        assertEq(token.balanceOf(other), 2e8);
    }

    function testOwnershipMovesOnlyWhenAccepted() public {
        vm.prank(owner);
        token.transferOwnership(other);
        assertEq(token.owner(), owner);
        vm.prank(other);
        token.acceptOwnership();
        assertEq(token.owner(), other);
        vm.prank(other);
        token.settle(51e8, HASH);
        assertEq(token.balanceOf(other), 1e8);
        assertEq(token.balanceOf(owner), 50e8);
    }

    function testRenouncingEndsIssueForever() public {
        vm.startPrank(owner);
        token.renounceOwnership();
        vm.expectRevert();
        token.settle(51e8, HASH);
        assertTrue(token.transfer(other, 1e8));
        vm.stopPrank();
    }
}
