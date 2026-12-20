---
name: "coupang"
description: "Use when the user wants to search Coupang, compare products or prices, or read product reviews there through Browser."
---
# Coupang

## Get there like a user

Coupang's bot detection answers "Access Denied" to a session that opens deep links directly. Never `goto` a search, category, product (`/vp/products/...`), or review URL, even one you already know.

- Open `https://www.coupang.com/` and go from there: type into the header search box (`검색어를 입력해주세요`) and press Enter, then click a result to open its product page.
- Use the page's own filters, sort options (`쿠팡 랭킹순`, `낮은가격순`, ...) and pagination links instead of editing URL parameters.
- Open reviews with the product page's `상품평` tab and its page buttons.
- If a page shows "Access Denied", go back to the home page and click through again instead of retrying the same URL.
