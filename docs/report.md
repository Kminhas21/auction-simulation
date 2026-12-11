---
title: "Credible Auctions in an Unreliable Network"
subtitle: "How Big Should the Deposit Be When Honest Reveals Fail?"
author: "Kabir Minhas · CS 6501, Economics of Distributed Systems · University of Virginia"
date: "December 2026"
---

## Abstract

The Deferred Revelation Auction (DRA) of Ferreira and Weinberg stops an auctioneer from cheating with fake bids by making every bidder lock a deposit when they commit and lose it if they do not reveal. The rule assumes a missing reveal is always a choice, but on a real network an honest reveal can crash, arrive late, or be censored, and that looks exactly like a hidden fake bid. Using exact formulas for a second-price auction with uniform values, I study how big the deposit has to be when honest reveals fail with probability $p$. First, if bidders decide to join after seeing their value, no deposit works for any $p > 0$: the auctioneer can place a fake bid in the gap that self-selection leaves above the reserve and never pay the deposit. Second, if bidders commit to joining before they see their value, a safe window of deposits survives: it starts at exactly $1 - r$, which equals the reserve here, and closes at a breaking point of roughly 15% failures with two bidders and 6 to 8% with five. Third, forfeited deposits should be burned: paying them to the auctioneer or to the winner turns censorship into a profitable attack.

# 1. Introduction

The point of a sealed-bid auction is that bidders can bid their true value and let the rules set the price. In a second-price auction this works well for bidders, but it gives the auctioneer an easy way to cheat. Because the winner pays the second-highest bid, the auctioneer can slip in a fake bid, a *shill*, just under the top bid and push the price up. Nobody can tell the shill apart from a real bidder. Akbarpour and Li [2] show this is not a quirk of one format: an optimal auction cannot be static, strategyproof, and credible all at once.

Ferreira and Weinberg [1] get around this with cryptography. In their Deferred Revelation Auction every bidder first posts a sealed commitment to their bid, then reveals it in a second round. The auctioneer must commit a shill before seeing the real bids, and if it lands above every real bid it has to be hidden, since revealing it would sell the item to the auctioneer. The DRA makes hiding expensive: anyone who commits and does not reveal loses a deposit $C$. Ferreira and Weinberg show that a deposit equal to the reserve price is enough to make every shill lose money on average [1, Thm. 4.1].

That proof treats every missing reveal as a decision. On a real network a reveal can go missing because the bidder's machine crashed, the network was too slow, the auctioneer censored it, or it was a shill being hidden. This is an old problem in distributed systems: you cannot reliably tell a crashed node from a slow one [9]. The rule cannot tell these cases apart either, so the deposit has to punish all of them the same way. If the deposit is too small, the shill pays off again. If it is too large, honest bidders who might fail through no fault of their own stop joining. The deposits that do both jobs form a *safe window*, and my question is how that window behaves as honest failures become more common.

I organize the paper around three design questions, which are the three questions my proposal feedback raised:

1. **Known failure rate.** If the failure probability $p$ is known, how big should the deposit be, and when does no deposit work?
2. **Uncertain failure rate.** If $p$ is only known to lie in a range, or is set by how long the reveal round stays open, how should the deposit and deadline be chosen?
3. **Strategic failures.** If the auctioneer can cause failures on purpose, by censoring reveals, does the deposit still keep it honest?

My contributions are:

- **Interim entry breaks the DRA (Proposition 2).** If bidders join after seeing their value, a shill hidden in the gap above the reserve never pays the deposit, so no deposit is safe for any $p > 0$.
- **The floor is exactly $1 - r$, and ex-ante entry keeps a window open (Propositions 1 and 3).** Failures do not move the floor; the window closes from the top, and the breaking point falls from about 15% at $n = 2$ to 2 to 4% at $n = 10$.
- **Burn, don't pay (Proposition 5).** Of the three forfeit rules I compare, burning is the only one under which neither shills nor censorship pay.
- **Design rules** for the deposit when $p$ is uncertain and for the reveal deadline.

All results come from an open-source Python package with exact formulas and 183 automated tests.^[Code, data, figures, and how to reproduce every result: <https://github.com/Kminhas21/auction-simulation>.]

# 2. Related Work

Akbarpour and Li [2] call an auction *credible* if the auctioneer cannot profit from a deviation that no single bidder could detect, and show that an optimal auction can be at most two of static, strategyproof, and credible. Ferreira and Weinberg [1] escape this trilemma with commitments and a fine for not revealing, paid to the winner; with values that have a monotone hazard rate, a fine equal to Myerson's reserve [6] makes the DRA computationally credible [1, Thm. 4.1]. They note that bidders "may naturally drop out between rounds due to latency issues" [1, p. 689], but treat every missing reveal the same way. Chitra, Ferreira, and Kulkarni [7] run credible auctions over a public broadcast channel, which is the bulletin-board setting I use; they assume that channel cannot be censored, which is the assumption Section 4.2 relaxes. Fines for aborting a protocol go back further: Bradford et al. [3] study the incentive problems that arise when bidders can abort cryptographic Vickrey auction protocols, and Bentov and Kumaresan [4] use Bitcoin deposits to penalize parties who abort. In all of these, aborting is a choice. On the systems side, the BAR model [5] separates Byzantine, altruistic, and rational participants; my honest bidders follow the protocol but can crash, while the auctioneer is rational. Fox, Pai, and Resnick [8] study block producers censoring competing bids in on-chain auctions, the rival-delay problem in Section 9.

# 3. Model

## 3.1 The auction

Table 1 lists every symbol used in the paper. An item is sold to $n$ bidders with private values $v_1, \dots, v_n$ drawn independently from the uniform distribution on $[0, 1]$. The auction is second-price with reserve $r = 0.5$, which is Myerson's optimal reserve for this distribution [6]. Values, prices, and deposits are all in the same unit, a fraction of the highest possible value. Write $b_1 \ge b_2$ for the highest and second-highest *revealed* bids. If $b_1 \ge r$ the top bidder wins and pays
$$\text{price} = \max(b_2, r),$$
otherwise there is no sale. Ties go to the real bidder (a probability-zero event with continuous values).

| Symbol | Meaning | Value used |
|:---------|:-------------------------------------------------------|:----------------------------|
| $n$ | number of bidders | 2, 3, 5 (and 10, 20, 50) |
| $v_i$ | bidder $i$'s private value | uniform on $[0,1]$ |
| $r$ | reserve price | 0.5 |
| $b_1, b_2$ | highest and second-highest revealed bid | |
| $C$ | deposit locked at commit, lost if no reveal | 0 to 1, step 0.02 |
| $p$ | chance an honest reveal fails | 0 to 0.5, step 0.01 |
| $s$ | the shill's bid | 0 to 1, step 0.005 |
| $\hat v$ | joining cutoff: bidders with $v \ge \hat v$ join (interim entry) | solved |
| $u(v)$ | expected gain of a bidder with value $v$ whose reveal arrives | exact |
| $C^*$ | floor: smallest deposit that deters every shill | |
| $C_{\max}$ | ceiling: largest deposit that keeps participation | |
| $p_{\max}$ | breaking point: smallest $p$ with no safe deposit | |
| $T, \lambda, \rho$ | reveal deadline, delay rate, cost of locked money per unit time | $\lambda = 1$, $\rho = 0.01$ |
| $\varepsilon$ | revenue loss allowed by the participation rule | 0.10 |

: Notation.

One auction runs as follows. Bidders decide whether to join (Section 3.4). Each joiner posts a sealed commitment to their true value and locks deposit $C$ on a public bulletin board; the auctioneer may also commit one shill bid $s$ and lock $C$ for it. Each honest reveal then fails independently with probability $p$, in which case the bid is dropped and the deposit forfeited. The shill's reveal never fails, since the auctioneer controls its own message. After seeing which real bids arrived, the auctioneer reveals or hides the shill, whichever pays more, and the highest revealed bid at or above $r$ wins at price $\max(b_2, r)$.

## 3.2 The shill

The auctioneer commits the shill *blind*, before seeing any bid. It knows $n$, $p$, and who tends to join, but not the values. After the reveals it compares two options:
$$\text{payoff} = \max\big(\text{price with the shill revealed},\ \ \text{price without the shill} - C\big).$$
There are three cases. If the shill lands between $\max(b_2, r)$ and $b_1$, revealing it raises the price to $s$; this is the *sweet spot*. If it lands below $\max(b_2, r)$, it changes nothing. If it lands above $b_1$ (an *overshoot*), revealing it means the auctioneer wins its own item and earns nothing, so it hides the shill and gives up the deposit. Because the auctioneer cannot lose more than the price it would have collected, the overshoot loss is $\min(C, \text{price})$. A deposit bigger than the price adds no extra deterrence. The shill's expected profit is
$$\text{profit}(s) = \mathbb{E}[\text{payoff with shill at } s] - \mathbb{E}[\text{honest revenue}],$$
and the auctioneer picks the $s$ that maximizes it. I allow one shill. Section 10 discusses what more shills would do.

## 3.3 Where forfeited deposits go

The original DRA pays forfeits to the winner [1]. I burn them: nobody receives them. Once honest bidders can fail, whoever receives the forfeits has a reason to make them fail; Section 8 tests this against paying the auctioneer and paying the winner. Burning assumes the deposits sit in escrow the auctioneer cannot touch, such as a smart contract.

## 3.4 Who joins: interim versus ex-ante entry

A bidder joins if what they expect to win beats what they expect to lose. A bidder whose reveal arrives and who has value $v$ expects to win
$$u(v) = \int_r^{v} G(x)^{\,n-1}\,dx, \qquad G(x) = 1 - (1-p)\big(1 - \max(x, \hat v)\big),$$
where $G(x)$ is the chance that one rival does *not* beat a bid of $x$: the rival either did not join, or its reveal failed, or its value is below $x$. This is the standard payoff identity for second-price auctions: a bidder's surplus is the integral of their chance of winning. Bidders assume no shill, since in the safe window the auctioneer is deterred and has no reason to use one.

The single choice that changes everything in this paper is *when* a bidder decides to join.

**Interim entry** (decide after seeing your value). A bidder joins if and only if
$$(1-p)\,u(v) \ \ge\ p\,C.$$
The right side is the same for everyone, while $u(v)$ is close to zero for values just above $r$. So low-value bidders drop out first, and in equilibrium only bidders with $v \ge \hat v$ join, where the cutoff $\hat v$ solves $(1-p)\,u(\hat v) = p\,C$ when every rival uses the same cutoff. For one bidder this gives $\hat v = r + pC/(1-p)$. With $p > 0$ and $C > 0$, the cutoff is always strictly above the reserve, since $u(r) = 0$.

**Ex-ante entry** (decide before seeing your value). This needs something that binds bidders to the decision, such as a standing deposit or subscription covering every auction in a market; a firm that can skip auctions it dislikes is back to interim entry. The expected forfeit $pC$ then works like an entry cost paid before values are known, as in auctions with costly entry [10]. Every bidder faces the same calculation, so everyone joins when
$$(1-p)\,\mathbb{E}[u(V)] \ \ge\ p\,C.$$
Past that point I report two versions: a conservative one where nobody joins, and the symmetric mixed equilibrium where each bidder joins with some probability $q$ (Section 6.3).

## 3.5 The safe window and the breaking point

For each $(n, p, C)$ I check three things:

- **Deterred:** no shill bid has positive expected profit, $\max_s \text{profit}(s) \le 0$.
- **Participation OK:** expected revenue is at least $(1 - \varepsilon)$ of the revenue at the same $p$ with no deposit, $R(p, C) \ge 0.9\,R(p, 0)$. Comparing at the same $p$ isolates the harm the deposit causes, since failures alone already lower revenue.
- **Has bidders:** at least one reveal can arrive. Without this, an auction where nobody joins would pass the first two checks trivially.

A deposit is *safe* if it passes all three. The floor $C^*$ is the smallest deterring deposit in a working auction, the ceiling $C_{\max}$ is the largest deposit with participation OK, and the safe window is the set of safe deposits. The breaking point $p_{\max}$ is the smallest $p$ at which the window is empty.

# 4. Network and Adversary Model

The deposit only makes sense relative to who can make a reveal go missing, and why. I separate three levels of threat.

## 4.1 Level A: random honest failures (Sections 6 and 7)

At this level nobody controls failures. Each honest reveal takes a random delay, and it fails if the delay is longer than the deadline $T$. I model the delay as exponential with rate $\lambda$, so
$$p(T) = P(\text{delay} > T) = e^{-\lambda T}.$$
Failures are independent across bidders and do not depend on a bidder's value. In practice, the sources of delay include mempool congestion and fee spikes on a blockchain, a bidder's node or wallet being offline, client bugs, and the bidder simply not being there when the reveal round opens.

The exponential is a modeling choice, not a measured fact; it gives a clean closed-form deadline (Section 7.2). The more important point is that, **as long as failures are independent across bidders and do not depend on value, every result in Section 6 depends on the delay only through one number, $p$**. Both conditions can fail: congestion hits everyone at once, and on a fee market a high-value bidder can pay for faster inclusion. The safe window and $p_{\max}$ are stated in terms of $p$, whatever produces it. Another delay distribution only changes how a deadline $T$ maps to $p$ (Section 9).

## 4.2 Level B: the auctioneer censors reveals (Section 8)

At this level some party blocks specific reveals on purpose, on the auctioneer's behalf. This needs real power over which messages get included, and it exists in at least three settings:

1. **The auctioneer runs or pays the sequencer.** On a rollup or app-specific chain with a single sequencer, the operator decides which transactions are included and when, and can leave out any reveal until the deadline passes. Many rollups let users force a transaction in through the base chain after a delay, so censorship is complete only when the reveal window is shorter than that delay. This is the clearest real case.
2. **The auctioneer bribes block producers.** On a chain like Ethereum, the auctioneer can pay builders or proposers to leave reveals out of their blocks. With a short reveal window, only a few blocks need to cooperate.
3. **The auctioneer runs the server.** In an off-chain auction, reveals go to the auctioneer's own server, which can simply drop them. This only fits my model if a third party holds the deposits; if the auctioneer holds them, burning cannot be checked and it becomes "pay the auctioneer" (Section 8).

I give the censor the strongest power: it sees each reveal's *contents* before blocking it, as with a public mempool. Unlike Level A, this is not independent across bidders and can target whichever bids help the auctioneer most. With many independent block producers and a long reveal window, censorship gets expensive and the threat moves back toward Level A. The party with inclusion power does not have to work for the auctioneer; a rival bidder could pay it instead, which is the open problem in Section 9.

## 4.3 Level C: threats I do not model

Correlated failures (one outage knocking out several reveals) and rival bidders delaying each other are outside my model; Section 9 discusses both.

## 4.4 What bidders know

I assume $p$ is common knowledge. In practice bidders would estimate it from past auctions, as a range rather than a number, and Section 7.1 handles this with a *robust* deposit that is safe for every $p$ in a range. Estimating it takes data: telling a 1% failure rate apart from 2% needs on the order of a thousand observed reveals. Censorship is different from a higher $p$, since it is targeted and depends on bids. But under burned forfeits a rational auctioneer gains nothing from censoring (Section 8), so, apart from the rival delay of Section 9, bidders only need to estimate the honest failure rate.

# 5. Method

**Exact computation.** For every $(n, p, C)$ cell I compute the joining cutoff, the expected revenue, and the shill's expected profit at every bid $s$ in closed form. The key object is $G(x)$ from Section 3.4, the chance that one bidder's revealed bid is at most $x$ (a missing bid counts as below everything). Bidders are independent, so the top two revealed bids follow standard order statistics, and both the shill's gain and its loss reduce to integrals of powers of $G$. $G$ is piecewise linear, so every integral has a closed form. Appendix A gives the formulas. The shill counts as deterred when its best profit is at most $10^{-12}$ (with 50 bidders the true profits get small enough that this tolerance matters; Section 6.1); I search $s$ on a 0.005 grid and refine around the best bid with a bounded optimizer, so a narrow spike between grid points is not missed. The full grid for both entry timings and all six values of $n$ runs in about 11 seconds.

**Validation.** Among the 183 automated tests: the exact profit matches hand-derived formulas, agrees with a 100,000-auction simulation within 4 standard errors on 27 cells, gives revenue exactly $5/12$ for $n = 2$, $p = 0$, and deters one bidder from exactly $C = 0.5$, as Ferreira and Weinberg's theorem predicts.

**Why not simulation.** My talk used Monte Carlo estimates; Appendix B explains why I replaced them and how the numbers changed. Censorship (Section 8) still uses simulation.

# 6. Question 1: How Big Should the Deposit Be When $p$ Is Known?

## 6.1 The floor is exactly $1 - r$

> **Proposition 1 (floor).** If every bidder joins, then for any $n$ and any $p < 1$, the shill is deterred if and only if $C \ge 1 - r$, provided $r \ge 1/2$. With $r = 0.5$ this gives $C^* = 0.5 = r$, matching Ferreira and Weinberg's fine [1, Thm. 4.1]. If $r < 1/2$, no deposit deters, even with $p = 0$.

*Proof.* With everyone joining, $G(x) = p + (1-p)x$ is linear above $r$, so $1 - G(s) = (1-p)(1-s)$ and $G(s)^n - G(r)^n = n(1-p)\int_r^s G^{n-1}$. For $C \le r$ the profit in Appendix A then simplifies to
$$\text{profit}(s) = n(1-p)\Big[\int_r^s G(t)^{\,n-1}dt\Big]\big((1 - s) - C\big),$$
which is at most zero for every $s > r$ exactly when $C \ge 1 - r$. For $C > r$ the loss only grows, so deterrence carries over when $r \ge 1/2$; but the extra loss vanishes as $s \to r$, so a bid just above $r$ still earns about $n(1-p)G(r)^{n-1}(s-r)(1 - 2r)$, which is positive when $r < 1/2$. $\square$

So **failures do not move the floor at all, and the window closes from the top.** One might expect failures to matter, since missing bids widen the gap between $b_1$ and $b_2$, but a missing top bid also forces more shills to overshoot, and the two effects cancel exactly. The grid reports $C^* = 0.36$ for $n = 50$ at $p = 0$; that is an artifact of my $10^{-12}$ tolerance, since the true profits there fall below it.

## 6.2 Interim entry: no deposit works

> **Proposition 2 (free-reserve shill).** Under interim entry, for any $p > 0$ and any $C > 0$ at which someone joins, a shill bid at $s = \hat v$ earns
> $$\text{profit}(\hat v) = (\hat v - r)\cdot P(\text{exactly one bidder reveals}) = (\hat v - r)\cdot n(1-p)(1-\hat v)\,G(\hat v)^{\,n-1} > 0,$$
> and no deposit prevents it. So the safe window is empty for every $p > 0$.

*Proof.* When bidders see their value before joining, only bidders with $v \ge \hat v$ join, so there will be literally no bids between the reserve and $\hat v$. The auctioneer knows this, so it places its shill right at $\hat v$. Now the shill can never overshoot a real bid, because every real bid that shows up is above it. So it never has to be hidden and never loses its deposit. There are three cases. If two or more bidders reveal, the second bid is already above $\hat v$ and the shill changes nothing. If exactly one bidder reveals, the price would have been $r$, and the shill raises it to $\hat v$. If nobody reveals, there is no real bid at all, so revealing the shill just means no sale, which is the same zero the auctioneer gets by running honestly. Either the shill raises the price or nothing happens; there is no bad outcome for the auctioneer. It works like a free, higher reserve price. At $C = 0$ an ordinary sweet-spot shill already profits, and if nobody joins there is no working auction, so no deposit is safe. $\square$

The deposit enters only through $\hat v$, and a bigger deposit makes things worse: it scares off more low-value bidders and widens the gap. With $n = 2$ and $p = 0.1$, the best shill earns 0.029 at $C = 0.3$, 0.041 at $C = 0.5$ (at $\hat v = 0.588$), and 0.068 at $C = 1$. Figure 1 shows the spike at $\hat v$. The exact computation agrees: the interim window is $[0.50, 1.0]$ at $p = 0$ and empty at every grid $p \ge 0.01$, for every $n$. Raising the reserve does not help; the gap just moves with it.

Three notes on scope. Bidders here decide to join assuming no shill; a bidder who expects it gains less from joining, so the cutoff rises and the gap grows, which only makes things worse. The violation is small when failures are rare: at $n = 2$ and $C = 0.5$ the shill gains 1.2% of revenue at $p = 0.01$, but 12% at $p = 0.1$. And the argument does not need failures at all: any cost of joining, such as locking the deposit, pushes $\hat v$ above $r$ and opens the gap.

![Shill profit by bid under interim entry, $n = 2$. Left: with no failures ($p = 0$), a deposit of 0.5 makes every bid lose. Right: at $p = 0.1$, every curve spikes at the cutoff $\hat v$, including $C = 0.5$. That spike is the free-reserve shill.](../figures/f2_interim.png){width=62%}

## 6.3 Ex-ante entry: a window survives, then breaks

When bidders commit to joining before seeing their value, everyone joins or nobody does. There is no gap for the shill to hide in, and the original deposit logic comes back.

> **Proposition 3 (ex-ante ceiling).** Under ex-ante entry, every bidder joins if and only if
> $$C \le C_{\text{cliff}}(p) = \frac{(1-p)\,\mathbb{E}[u(V)]}{p},$$
> and revenue drops to zero past this point. With the floor at $C^* = r$ (Proposition 1), the safe window is $[r,\ C_{\text{cliff}}(p)]$ and the breaking point solves $(1-p)\,\mathbb{E}[u(V)] = r\,p$.

*Proof.* Every bidder faces the same gain $\mathbb{E}[u(V)]$ and the same expected forfeit $pC$, so all join or none do. While everyone joins, the deposit does not change who bids, so revenue equals the no-deposit revenue and the participation check passes; past the cliff nobody joins. The cliff falls as $p$ rises: $\mathbb{E}[u(V)]$ actually rises a little with $p$, since a rival's failed reveal helps you win, but the $1/p$ factor dominates (I checked this on the whole grid), so the window closes at a single root. $\square$

This is why, in this version, the ceiling is a cliff and the 90% threshold does not matter: I reran every cell with $\varepsilon = 0.05$ and $0.20$ and got identical breaking points. But "nobody joins" past the cliff is a choice, not an equilibrium, since a lone entrant facing no rivals would gain. In the symmetric mixed equilibrium each bidder joins with the probability $q$ that makes joining break even, which acts exactly like a higher failure rate $1 - q(1-p)$. Participation then falls smoothly instead of at a cliff, so the breaking point rises slightly and does depend on $\varepsilon$ (Table 2; at $n = 10$ it is 0.027, 0.036, and 0.057 for $\varepsilon = 0.05, 0.10, 0.20$). The all-or-nothing numbers are the conservative ones. For $n = 2$ and $p = 0.1$, $\mathbb{E}[u(V)] = 0.0875$, so the cliff sits at $0.9 \times 0.0875 / 0.1 = 0.7875$, and the safe window is $[0.50, 0.78]$ on the grid.

| $n$ | 2 | 3 | 5 | 10 | 20 | 50 |
|:---------------------|------:|------:|------:|------:|------:|------:|
| $p_{\max}$, all-or-nothing (exact root) | 0.152 | 0.112 | 0.061 | 0.018 | 0.005 | 0.0008 |
| $p_{\max}$, mixed entry ($\varepsilon = 0.1$) | 0.158 | 0.124 | 0.079 | 0.036 | 0.018 | 0.009 |
| $p_{\max}$ (first empty grid $p$) | 0.16 | 0.12 | 0.07 | 0.02 | 0.01 | 0.01 |
| window at $p = 0.1$ | 0.50–0.78 | 0.50–0.56 | none | none | none | none |

: Ex-ante breaking points and windows (all-or-nothing entry unless noted). The exact root solves the equation in Proposition 3; the grid value is the first $p$ on the 0.01 grid with an empty window.

![Ex-ante safe window for $n = 2, 3, 5$. The floor stays flat at 0.5 while the ceiling falls as failures rise. They cross at the breaking point $p_{\max}$.](../figures/f1_ex_ante.png){width=76%}

Figure 2 is the shape my proposal predicted, but the prediction only holds under ex-ante entry.

## 6.4 More bidders make it worse

One might expect a busier market to help. It does the opposite (Table 2, and Figure 3 in the appendix). The floor does not move, but the ceiling collapses. With more rivals, each bidder expects to win less, so $\mathbb{E}[u(V)]$ shrinks fast: from 0.083 with two bidders to 0.0090 with ten and 0.0004 with fifty (at $p = 0$). A deposit at risk then scares bidders off at a much lower failure rate. With 10 bidders the breaking point is 2 to 4%, and with 50 it is under 1%.

# 7. Question 2: What If $p$ Is Uncertain or Set by the Deadline?

## 7.1 A deposit that is safe for a range of $p$

Usually the designer does not know $p$ exactly. Suppose it is only known to lie in $[p_{lo}, p_{hi}]$. A *robust* deposit is one that is safe at every $p$ in that range:
$$\text{Robust} = \bigcap_{p \in [p_{lo},\, p_{hi}]} \text{Safe}(p).$$
Because the floor is flat at $r$ and the cliff falls as $p$ rises, the robust window is simply $[r,\ C_{\text{cliff}}(p_{hi})]$: the worst failure rate decides it. For $p$ between 2% and 10%, the robust window is $[0.50, 0.78]$ for $n = 2$, $[0.50, 0.56]$ for $n = 3$, and empty for $n = 5$. So: **size the deposit for the worst failure rate you expect**. The robust breaking point equals the known-$p$ one (Figure 4, appendix).

## 7.2 How long should the reveal round stay open?

A natural question is why not just set a very long deadline, so that almost every honest reveal arrives. The answer is that a long deadline keeps every bidder's deposit locked up, and locked money has a cost $\rho$ per unit of time (I measure time in mean delays $1/\lambda$, so $\rho = 0.01$ is 1% per mean delay). A bidder's expected cost from the deposit is
$$K(T) = p(T)\,C + \rho\,C\,T = e^{-\lambda T}\,C + \rho\,C\,T.$$

> **Proposition 4 (cost-minimizing deadline).** If $\lambda > \rho$, $K(T)$ is minimized at
> $$T^* = \frac{\ln(\lambda/\rho)}{\lambda},$$
> where the failure rate is exactly $p(T^*) = \rho/\lambda$.

*Proof.* $K'(T) = -\lambda C e^{-\lambda T} + \rho C = 0$ at $e^{-\lambda T} = \rho/\lambda$, and $K'' > 0$. $\square$ With $\lambda = 1$ and $\rho = 0.01$, $T^* = 4.61$ time units and $p(T^*) = 0.01$. But the lock-up cost $\rho C T^*$ also counts against joining. Including it, the ex-ante cliff at $T^*$ stays above the 0.5 floor for up to 5 bidders (0.53 at $n = 5$) and drops to 0.16 at $n = 10$. So for markets of 10 or more, even the cost-minimizing deadline leaves no safe deposit.

The deadline that gives the *widest* window differs slightly, because lock-up cost also lowers willingness to join; it is $T = 3.0$ for $n = 2$ and $4.25$ for $n = 3$ and $5$, and under interim entry no deadline helps (Figure 5, appendix).

# 8. Question 3: What If the Auctioneer Controls Failures?

When every missing reveal is a choice, paying forfeits to the winner and burning them are equivalent for deterring the shill: either way the auctioneer loses $C$ when it hides one. They stop being equivalent once honest reveals can fail, and even more once someone can censor reveals for the auctioneer (Level B). I compare three rules for where forfeits go, at $n = 3$, $p = 0.1$, with everyone joining, using 100,000 simulated auctions per point. For each rule the auctioneer picks its best strategy among running honestly, adding a shill, censoring (trying every subset of arrived reveals), or both.

| forfeits go to | shill only | censor only | shill + censor |
|:--|--:|--:|--:|
| burned (nobody) | $\approx 0$ | 0 | $\approx 0$ |
| the auctioneer | +0.077 | +2.205 | +2.205 |
| the winner | +0.117 | 0 | +2.507 |

: Auctioneer's gain over running honestly at $C = 1$. Honest revenue is 0.493 (simulated; exact 0.495) under burning and paying the winner, and 0.795 when the auctioneer keeps forfeits.

> **Proposition 5 (burning makes censorship useless).** Under burned forfeits, censoring never raises the auctioneer's revenue, for any $n$, $p$, $C$, or shill strategy.

*Proof.* Censoring a real reveal removes a bid, which weakly lowers $\max(b_2, r)$ or removes the winner, and the victim's deposit goes to nobody. Both options for a shill (reveal it, or hide it and lose $C$) also pay weakly less with fewer real bids. $\square$

(The tiny simulated shill gain under burning, +0.0002, comes from choosing the best bid on the same draws it is scored on; the exact formula gives zero.) The other two rules fail twice. First, even with only random failures they pay a shill: if forfeits go to the winner, a revealed shill that wins collects the deposits of bidders who failed (+0.117); if they go to the auctioneer, hiding the shill costs nothing (+0.077). Second, censorship becomes profitable and grows with the deposit: at $C = 1$ the best attack censors all three bidders and collects $3C$ (plus a shill under the winner rule) (Figure 6, appendix). Of these three rules, burning is the only one under which nothing pays. It is not free, though. Each auction burns $npC$ on average (0.1 at $n = 2$, $p = 0.1$, $C = 0.5$), and bidders bear all of it. Paying the winner hands some back and raises participation (the $n = 2$, $p = 0.1$ cliff moves from 0.7875 to 1.43), but opens the shill attack above.

# 9. Relaxing the Network Assumptions

**Heavy-tailed delays.** If delays have a heavy tail, $p(T)$ falls slowly. For a Pareto tail $p(T) = (T/T_0)^{-\alpha}$, getting below a breaking point $p_{\max}$ needs $T \ge T_0\, p_{\max}^{-1/\alpha}$. With $\alpha = 1$ and two bidders that is about $6.6\,T_0$, and with ten bidders about $55\,T_0$, which is far more lock-up than with exponential delays. The window itself does not change, but the deadline needed to reach it can become impractical.

**Correlated failures.** If one outage can knock out several reveals at once, failures cluster. A bidder whose reveal arrives is then more likely to face rivals whose reveals also arrived, so joining is worth less, and the chance that exactly one or no bid arrives changes, which moves the shill's gain and loss. I did not compute this.

**Paying for inclusion.** On a fee market bidders can buy a lower $p$ with higher fees, and high-value bidders have more reason to. Then $p$ depends on value: low-value bidders face both a smaller gain and a higher failure rate, which should widen the interim gap.

**Rival bidders delaying each other.** This is the case I consider the most important open problem. A bidder who can delay a competitor's reveal removes a rival, which lowers the price they pay, and the victim loses their deposit. On a blockchain the cheapest way to do this is to pay the block producer, the censorship of competing bids that Fox, Pai, and Resnick study [8]. Burning the forfeit does not help here, because the attacker gains from the lower price, not from the deposit. Deposits punish the victim and do nothing to the attacker. Defending against it probably needs something beyond the deposit, like a grace period or a refund for a reveal that can prove it was sent on time.

**A different fix: timed commitments.** Boneh and Naor's timed commitments [11] can be forced open by anyone willing to spend a set amount of computation. If bids were committed this way, a missing reveal could be recovered instead of punished, so honest failures would not need a deposit at all, and a hidden shill could no longer stay hidden. This moves the problem rather than removing it: someone has to pay for forcing commitments open, the auction has to wait for it, and whoever does the forcing could collude with the auctioneer, for example by opening only the bids that help it. Working out who reveals and who pays, with latency and failures, is the natural next step.

# 10. Limitations and Conclusion

**Limitations.** I allow one shill; more could raise the floor, so my breaking points are optimistic, while all-or-nothing entry makes them conservative. The shill pays no lock-up cost. Values are uniform, the floor result needs $r \ge 1/2$, and I did not re-optimize the reserve. The censorship numbers cover one simulated setting, though Proposition 5 holds in general.

**Conclusion.** The DRA deposit must punish a hidden shill without punishing an honest bidder whose reveal failed, and on an unreliable network those jobs collide. What matters most is when bidders join: after seeing their value, no deposit is safe at any failure rate above zero; before, a deposit of $1 - r$ stays safe up to about 15% failures with two bidders, less in bigger markets. Either way, burn forfeits, and count anyone who can delay reveals as part of the threat model.

# Use of AI Tools

I used Claude (Anthropic), through Claude Code, to plan this paper and to generate the code for the implementation logic, after going back and forth with it on planning each part of the implementation.

# References

[1] Matheus V. X. Ferreira and S. Matthew Weinberg. 2020. Credible, Truthful, and Two-Round (Optimal) Auctions via Cryptographic Commitments. In *Proceedings of the 21st ACM Conference on Economics and Computation (EC '20)*. ACM, 683–712. <https://doi.org/10.1145/3391403.3399495>

[2] Mohammad Akbarpour and Shengwu Li. 2020. Credible Auctions: A Trilemma. *Econometrica* 88, 2, 425–467. <https://doi.org/10.3982/ECTA15925>

[3] Phillip G. Bradford, Sunju Park, Michael H. Rothkopf, and Heejin Park. 2008. Protocol Completion Incentive Problems in Cryptographic Vickrey Auctions. *Electronic Commerce Research* 8, 1–2, 57–77. <https://doi.org/10.1007/s10660-008-9013-1>

[4] Iddo Bentov and Ranjit Kumaresan. 2014. How to Use Bitcoin to Design Fair Protocols. In *Advances in Cryptology – CRYPTO 2014*, LNCS 8617. Springer, 421–439. <https://doi.org/10.1007/978-3-662-44381-1_24>

[5] Amitanand S. Aiyer, Lorenzo Alvisi, Allen Clement, Mike Dahlin, Jean-Philippe Martin, and Carl Porth. 2005. BAR Fault Tolerance for Cooperative Services. In *Proceedings of the 20th ACM Symposium on Operating Systems Principles (SOSP '05)*, 45–58. <https://doi.org/10.1145/1095810.1095816>

[6] Roger B. Myerson. 1981. Optimal Auction Design. *Mathematics of Operations Research* 6, 1, 58–73. <https://doi.org/10.1287/moor.6.1.58>

[7] Tarun Chitra, Matheus V. X. Ferreira, and Kshitij Kulkarni. 2024. Credible, Optimal Auctions via Public Broadcast. In *6th Conference on Advances in Financial Technologies (AFT 2024)*, LIPIcs 316, 19:1–19:16. <https://doi.org/10.4230/LIPIcs.AFT.2024.19>

[8] Elijah Fox, Mallesh M. Pai, and Max Resnick. 2023. Censorship Resistance in On-Chain Auctions. In *5th Conference on Advances in Financial Technologies (AFT 2023)*, LIPIcs 282, 19:1–19:20. <https://doi.org/10.4230/LIPIcs.AFT.2023.19>

[9] Michael J. Fischer, Nancy A. Lynch, and Michael S. Paterson. 1985. Impossibility of Distributed Consensus with One Faulty Process. *Journal of the ACM* 32, 2, 374–382. <https://doi.org/10.1145/3149.214121>

[10] R. Preston McAfee and John McMillan. 1987. Auctions with Entry. *Economics Letters* 23, 4, 343–347. <https://doi.org/10.1016/0165-1765(87)90142-X>

[11] Dan Boneh and Moni Naor. 2000. Timed Commitments. In *Advances in Cryptology – CRYPTO 2000*, LNCS 1880. Springer, 236–254. <https://doi.org/10.1007/3-540-44598-6_15>

# Appendix A. Exact Formulas

Fix $n$, $p$, $C$, and the joining cutoff $c$ ($c = \hat v$ for interim entry, $c = 0$ when everyone joins ex-ante). Describe each honest bidder by their revealed bid, which is missing if they did not join or their reveal failed. The chance that one bidder's revealed bid is at most $x$, counting a missing bid as below everything, is
$$G(x) = 1 - (1-p)\big(1 - \max(x, c)\big).$$
$G$ is constant on $[0, c)$ and linear with slope $1-p$ above $c$, so every integral of $G^k$ has a closed form. Bidders are independent, so for the top two revealed bids $b_1 \ge b_2$ and $t < s$,
$$P(b_2 \le t,\ b_1 \ge s) = n\,G(t)^{\,n-1}\big(1 - G(s)\big).$$

**Shill profit** (burned forfeits, $s > r$; profit is 0 for $s \le r$). Let $M = \max(b_2, r)$ be the honest price. The shill gains $s - M$ when $M \le s \le b_1$, and loses $\min(C, M)$ when it overshoots, $r \le b_1 < s$:
$$\text{profit}(s) = A(s) - B(s),$$
$$A(s) = n\big(1 - G(s)\big)\int_r^{s} G(t)^{\,n-1}\,dt,$$
$$B(s) = \min(C, r)\big(G(s)^n - G(r)^n\big) + \int_r^{\min(C, s)} \Big[G(s)^n + (n-1)\,G(u)^n - n\,G(s)\,G(u)^{\,n-1}\Big]du.$$
The integral in $B$ is the extra loss when the honest price $M = b_2$ lies between $r$ and $C$; it is zero when $C \le r$.

**Revenue.**
$$R = r\big(1 - G(r)^n\big) + (1 - r) - n\int_r^1 G(t)^{\,n-1}dt + (n-1)\int_r^1 G(t)^n\,dt.$$

**Bidder gain.** $u(v) = \int_r^v G(x)^{\,n-1}dx$ with the rivals' cutoff $c$. The interim cutoff $\hat v$ solves $(1-p)\,u(\hat v) = p\,C + \rho\,C\,T$ with rivals at cutoff $\hat v$ (the $\rho C T$ term is only used in the deadline analysis), and is found with Brent's method.

# Appendix B. Simulation versus Exact Results

My first version, and my talk, estimated the shill's profit with 100,000 simulated auctions per cell. Testing about 200 shill bids per cell for profit above 2 standard errors produced a false alarm that cut one breaking point from 0.13 to 0.02; the stricter 3 s.e. rule biased the floor low (0.46 to 0.48); and with 20 or more bidders the shill's rare losses were often missing from the sample. Exact formulas remove all three problems.

| quantity | Monte Carlo, 3 s.e. rule (talk) | exact (this paper) |
|:--|:--|:--|
| floor $C^*$ | 0.46 to 0.48 | 0.50 |
| ex-ante $p_{\max}$, $n = 2, 3, 5$ | 0.17, 0.12, 0.07 | 0.16, 0.12, 0.07 (grid) |
| ex-ante $p_{\max}$, $n = 10, 20, 50$ | 0.03, unreliable, unreliable | 0.02, 0.01, 0.01 (grid) |
| window at $p = 0.1$, $n = 2$ | [0.46, 0.78] | [0.50, 0.78] |
| robust window, $n = 2$ | [0.48, 0.78] | [0.50, 0.78] |
| widest-window deadline, $n = 2, 3, 5$ | 3.0, 4.5, 4.25 | 3.0, 4.25, 4.25 |
| interim $p_{\max}$ | 0.01 | 0.01 (any $p > 0$, Prop. 2) |

: How the numbers changed when simulation was replaced by exact formulas.

# Appendix C. Additional Figures

![Ex-ante ceilings for $n = 2$ to 50 against the flat floor at 0.5. Larger markets break at much lower failure rates.](../figures/f7_ex_ante.png){width=70%}

![Robust window (ex-ante) for $p \in [0.02, p_{hi}]$ as $p_{hi}$ grows, against the known-$p$ floor and ceiling.](../figures/f6_ex_ante.png){width=90%}

![Deadline (ex-ante). Left: bidder cost $K(T)/C$, minimized at $T^* = 4.61$. Right: safe window width against the deadline.](../figures/f3_ex_ante.png){width=95%}


![Auctioneer payoff by strategy under each forfeit rule ($n = 3$, $p = 0.1$, everyone joins). Under burning no strategy beats honest; under the other two rules, censoring gains more as the deposit grows.](../figures/f5_forfeit_regimes.png){width=100%}
