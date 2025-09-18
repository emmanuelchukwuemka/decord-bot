// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

interface IERC20 {
    function transferFrom(address from, address to, uint256 amount) external returns (bool);
    function transfer(address to, uint256 amount) external returns (bool);
    function balanceOf(address account) external view returns (uint256);
}

contract CrosuiteAirdropTip {
    address public owner;
    IERC20 public token;
    
    // Fee configuration (in basis points, 1% = 100, 0.5% = 50)
    uint256 public airdropFeeRate = 100; // 1% default fee
    address public feeRecipient;
    
    // Airdrop campaign structure
    struct AirdropCampaign {
        address creator;
        string campaignId;
        uint256 totalAmount;
        uint256 amountPerClaim;
        uint256 maxClaimants;
        uint256 claimants;
        uint256 endTime;
        bool isActive;
    }
    
    mapping(string => AirdropCampaign) public airdropCampaigns;
    mapping(string => mapping(address => bool)) public hasClaimed;
    
    event AirdropExecuted(address indexed sender, address[] recipients, uint256[] amounts);
    event TipSent(address indexed sender, address indexed recipient, uint256 amount);
    event AirdropCampaignCreated(
        string indexed campaignId,
        address indexed creator,
        uint256 totalAmount,
        uint256 amountPerClaim,
        uint256 maxClaimants,
        uint256 endTime,
        uint256 fee
    );
    event AirdropClaimed(string indexed campaignId, address indexed claimer, uint256 amount);
    event FeesCollected(address indexed feeRecipient, uint256 amount);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not authorized");
        _;
    }

    constructor(address _token) {
        owner = msg.sender;
        token = IERC20(_token);
        feeRecipient = msg.sender; // Owner receives fees by default
    }
    
    // Set the fee rate (only owner)
    function setFeeRate(uint256 _feeRate) external onlyOwner {
        require(_feeRate <= 1000, "Fee rate too high"); // Max 10%
        airdropFeeRate = _feeRate;
    }
    
    // Set fee recipient (only owner)
    function setFeeRecipient(address _feeRecipient) external onlyOwner {
        require(_feeRecipient != address(0), "Invalid fee recipient");
        feeRecipient = _feeRecipient;
    }
    
    // Calculate fee for a given amount
    function calculateFee(uint256 amount) public view returns (uint256) {
        return (amount * airdropFeeRate) / 10000;
    }
    
    // Create airdrop campaign with automatic token collection + fee
    function createAirdropWithFee(
        string memory campaignId,
        uint256 amountPerClaim,
        uint256 maxClaimants,
        uint256 endTime
    ) external {
        require(bytes(campaignId).length > 0, "Invalid campaign ID");
        require(!airdropCampaigns[campaignId].isActive, "Campaign already exists");
        require(amountPerClaim > 0, "Amount must be greater than 0");
        require(maxClaimants > 0, "Max claimants must be greater than 0");
        require(endTime > block.timestamp, "End time must be in the future");
        
        uint256 totalAmount = amountPerClaim * maxClaimants;
        uint256 fee = calculateFee(totalAmount);
        uint256 totalRequired = totalAmount + fee;
        
        // Transfer tokens + fee from creator to contract
        require(
            token.transferFrom(msg.sender, address(this), totalRequired),
            "Failed to collect tokens and fee"
        );
        
        // Transfer fee to fee recipient
        if (fee > 0) {
            require(token.transfer(feeRecipient, fee), "Fee transfer failed");
            emit FeesCollected(feeRecipient, fee);
        }
        
        // Create campaign
        airdropCampaigns[campaignId] = AirdropCampaign({
            creator: msg.sender,
            campaignId: campaignId,
            totalAmount: totalAmount,
            amountPerClaim: amountPerClaim,
            maxClaimants: maxClaimants,
            claimants: 0,
            endTime: endTime,
            isActive: true
        });
        
        emit AirdropCampaignCreated(
            campaignId,
            msg.sender,
            totalAmount,
            amountPerClaim,
            maxClaimants,
            endTime,
            fee
        );
    }
    
    // Claim airdrop tokens
    function claimAirdrop(string memory campaignId, address recipient) external returns (bool) {
        AirdropCampaign storage campaign = airdropCampaigns[campaignId];
        
        require(campaign.isActive, "Campaign does not exist or is inactive");
        require(block.timestamp <= campaign.endTime, "Campaign has expired");
        require(campaign.claimants < campaign.maxClaimants, "Max claimants reached");
        require(!hasClaimed[campaignId][recipient], "Already claimed");
        
        // Mark as claimed
        hasClaimed[campaignId][recipient] = true;
        campaign.claimants++;
        
        // Transfer tokens to recipient
        require(token.transfer(recipient, campaign.amountPerClaim), "Transfer failed");
        
        // Deactivate campaign if max claimants reached
        if (campaign.claimants >= campaign.maxClaimants) {
            campaign.isActive = false;
        }
        
        emit AirdropClaimed(campaignId, recipient, campaign.amountPerClaim);
        return true;
    }
    
    // Get campaign info
    function getCampaign(string memory campaignId) external view returns (
        address creator,
        uint256 totalAmount,
        uint256 amountPerClaim,
        uint256 maxClaimants,
        uint256 claimants,
        uint256 endTime,
        bool isActive
    ) {
        AirdropCampaign storage campaign = airdropCampaigns[campaignId];
        return (
            campaign.creator,
            campaign.totalAmount,
            campaign.amountPerClaim,
            campaign.maxClaimants,
            campaign.claimants,
            campaign.endTime,
            campaign.isActive
        );
    }
    
    // Check if address has claimed from campaign
    function hasClaimedAirdrop(string memory campaignId, address user) external view returns (bool) {
        return hasClaimed[campaignId][user];
    }

    // Legacy functions for backward compatibility
    function deposit(uint256 amount) external {
        require(token.transferFrom(msg.sender, address(this), amount), "Transfer failed");
    }

    function airdrop(address[] calldata recipients, uint256[] calldata amounts) external onlyOwner {
        require(recipients.length == amounts.length, "Mismatched arrays");
        for (uint256 i = 0; i < recipients.length; i++) {
            require(token.transfer(recipients[i], amounts[i]), "Airdrop transfer failed");
        }
        emit AirdropExecuted(msg.sender, recipients, amounts);
    }

    function tip(address recipient, uint256 amount) external onlyOwner {
        require(token.transfer(recipient, amount), "Tip transfer failed");
        emit TipSent(msg.sender, recipient, amount);
    }

    function withdraw(uint256 amount) external onlyOwner {
        require(token.transfer(owner, amount), "Withdraw failed");
    }
    
    // Emergency function to cancel campaign (only owner)
    function cancelCampaign(string memory campaignId) external onlyOwner {
        AirdropCampaign storage campaign = airdropCampaigns[campaignId];
        require(campaign.isActive, "Campaign not active");
        
        uint256 remainingTokens = (campaign.maxClaimants - campaign.claimants) * campaign.amountPerClaim;
        if (remainingTokens > 0) {
            require(token.transfer(campaign.creator, remainingTokens), "Refund failed");
        }
        
        campaign.isActive = false;
    }
}
