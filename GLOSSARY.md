# Crashed or Cheating? — Deposit Sizing in Commit-Reveal Auctions

A Deferred Revelation Auction run on a public bulletin board, where honest bidders' reveals can fail and the auctioneer may place a shill bid. The language below separates what is chosen, what is accidental, and what anyone can observe.

## Auction

**Deferred Revelation Auction (DRA)**:
A two-round sealed-bid second-price auction with reserve: bidders publish commitments to bids, then reveal them; only revealed bids count.
_Avoid_: commit-reveal auction (fine informally, but name the mechanism)

**Public bulletin board**:
The shared channel (e.g. a blockchain) where all commitments and reveals are posted, so every participant sees the same set of commitments.
_Avoid_: broadcast channel, chain (when the model, not a specific chain, is meant)

**Value (v)**:
What the item is privately worth to a bidder.

**Bid**:
The number a bidder commits to; honest bidders bid their value.

**Reserve (r)**:
The seller's minimum price; if no revealed bid reaches it, there is no sale.
_Avoid_: reserve deduction, floor price

**Revenue**:
What the winner pays the seller.
_Avoid_: profit, price minus reserve

**Joiner**:
A potential bidder who decides to commit and post the deposit.
_Avoid_: participant (ambiguous with the auctioneer)

**Cutoff (v̂)**:
The value above which bidders choose to join.

**Interim participation**:
Each bidder decides whether to join after learning their own value, so low-value bidders drop out first.
_Avoid_: value-based entry

**Ex-ante participation**:
Bidders decide whether to join before learning their value (e.g. by joining a platform), so either everyone joins or nobody does.
_Avoid_: up-front entry, membership

## Deposit

**Deposit (C)**:
The fixed amount every committer, including a shill, posts at commit time; returned on reveal, forfeited on non-reveal.
_Avoid_: collateral, fine (use only when quoting the papers)

**Forfeit**:
Losing the deposit because of a non-reveal. In this project a forfeited deposit is burned: nobody receives it.
_Avoid_: penalty, confiscation

**Deadline (T)**:
The time by which a reveal must arrive to count.

## Non-reveals

**Non-reveal**:
A committed bid that is never revealed by the deadline — the only thing outsiders can observe. Every non-reveal is either a reveal failure or a conceal, and outsiders cannot tell which.
_Avoid_: missing bid, dropout

**Reveal failure**:
An honest bidder's reveal that does not arrive by the deadline (crash or delay); involuntary, happens with probability p.
_Avoid_: crash, timeout, late reveal (as separate terms)

**Failure rate (p)**:
The probability that an honest bidder's reveal fails, independent of value and of other bidders.

**Conceal**:
The auctioneer deliberately withholding its shill's reveal.
_Avoid_: hide, withhold

**Censorship**:
The auctioneer causing an honest bidder's reveal to fail on purpose.
_Avoid_: dropping, blocking

## Attack and deterrence

**Auctioneer**:
The party running the auction and selling the item; may cheat in ways bidders cannot detect.
_Avoid_: seller (when cheating is the topic), platform

**Shill**:
A fake bid committed by the auctioneer under a fake identity, before seeing any real bid.
_Avoid_: fake bid, sybil bid

**Sweet spot**:
A shill landing between the top two revealed real bids (and above the reserve), which raises the winner's price.

**Overshoot**:
A shill landing above the top revealed real bid, forcing the auctioneer to conceal it (forfeit) or reveal it (no sale).

**Value gap**:
The range of values [r, v̂) in which no joiner's bid can lie under interim participation.

**Free-reserve shill**:
A shill placed at the cutoff v̂ under interim participation: it never overshoots, so it is never concealed and acts as a risk-free reserve price that no deposit deters.
_Avoid_: safe shill, gap shill

**Credible**:
An auction is credible when no cheating the bidders cannot detect earns the auctioneer more than running it honestly.
_Avoid_: trustworthy, secure (credibility is not secrecy of bids)

**Deterrence threshold (C\*)**:
The smallest deposit at which no shill bid is profitable while some joiner's reveal can still arrive (an auction with no arriving bids deters nothing).
_Avoid_: minimum collateral

**Participation ceiling (C_max)**:
The largest deposit at which honest participation stays high enough (revenue within ε of the no-deposit revenue at the same p).

**Safe window**:
The deposits between the deterrence threshold and the participation ceiling.
_Avoid_: safe range (the proposal's wording)

**Breaking point (p_max)**:
The smallest failure rate at which the safe window is empty.
