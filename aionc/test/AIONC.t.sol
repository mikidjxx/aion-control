// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "forge-std/Test.sol";
import "../contracts/AIONC.sol";
contract AIONCTest is Test {
 AIONC token;
 address reviewer = address(0x1234);
 address owner = address(0x5678);
 function setUp() public { token = new AIONC(address(this), reviewer, address(0xABCD)); }
 function testInitialSupply() public view { assertEq(token.totalSupply(), 50e6); assertEq(token.balanceOf(address(0xABCD)),50e6); }
 function testCredit() public { vm.prank(reviewer); token.credit(owner, bytes32(uint256(1)), 2); assertEq(token.balanceOf(owner), 2e6); }
 function testUnauthorized() public { vm.expectRevert(); token.credit(owner, bytes32(uint256(1)), 2); }
 function testDuplicate() public { vm.startPrank(reviewer); token.credit(owner, bytes32(uint256(1)), 2); vm.expectRevert(); token.credit(owner, bytes32(uint256(1)), 2); vm.stopPrank(); }
 function testDailyCap() public { vm.startPrank(reviewer); for(uint256 i=1;i<=100;i++) token.credit(owner,bytes32(i),4); vm.expectRevert(); token.credit(owner,bytes32(uint256(101)),4); vm.warp(block.timestamp+1 days); token.credit(owner,bytes32(uint256(101)),4); vm.stopPrank(); assertEq(token.totalSupply(),1060e6); }
 function testTransfer() public { vm.prank(reviewer); token.credit(owner,bytes32(uint256(1)),2); vm.prank(owner); assertTrue(token.transfer(address(0x9999),1e6)); assertEq(token.balanceOf(address(0x9999)),1e6); assertEq(token.balanceOf(owner),1e6); }
}
