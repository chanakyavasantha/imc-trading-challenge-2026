# Round 1 Signal Scan

Generated from raw price data in `data/ROUND1`.

This report brute-forces feature relationships against the next-tick mid-price move.

## Day -2

### ASH_COATED_OSMIUM

Top correlations:
- `top_imbalance` corr `0.6466` over `9981` rows
- `micro_minus_book_mid` corr `0.3147` over `9186` rows
- `ask_gap` corr `0.2397` over `9581` rows

Top threshold edges:
- `top_imbalance < 0.5556`: avg next move `-6.6786`, hit rate `0.963`, count `574`
- `top_imbalance > 0.5556`: avg next move `6.7000`, hit rate `0.951`, count `570`
- `top_imbalance < 0.3953`: avg next move `-4.8276`, hit rate `0.924`, count `966`
- `top_imbalance > 0.3953`: avg next move `4.6839`, hit rate `0.910`, count `957`
- `ask_gap > 6.0000`: avg next move `4.3490`, hit rate `0.931`, count `245`

### INTARIAN_PEPPER_ROOT

Top correlations:
- `top_imbalance` corr `0.6391` over `9983` rows
- `micro_minus_book_mid` corr `0.3025` over `9215` rows
- `ask_gap` corr `0.2484` over `9612` rows

Top threshold edges:
- `top_imbalance > 0.4667`: avg next move `4.9851`, hit rate `0.918`, count `502`
- `top_imbalance < 0.4667`: avg next move `-4.9206`, hit rate `0.919`, count `529`
- `ask_gap > 3.0000`: avg next move `3.8760`, hit rate `0.905`, count `242`
- `top_imbalance > 0.3714`: avg next move `3.5396`, hit rate `0.875`, count `871`
- `top_imbalance < 0.3714`: avg next move `-3.4148`, hit rate `0.874`, count `898`

## Day -1

### ASH_COATED_OSMIUM

Top correlations:
- `top_imbalance` corr `0.6518` over `9982` rows
- `micro_minus_book_mid` corr `0.3364` over `9224` rows
- `ask_gap` corr `0.2493` over `9605` rows

Top threshold edges:
- `top_imbalance < 0.8519`: avg next move `-8.1984`, hit rate `0.966`, count `383`
- `top_imbalance > 0.8519`: avg next move `7.7893`, hit rate `0.961`, count `382`
- `top_imbalance < 0.5294`: avg next move `-6.6736`, hit rate `0.969`, count `579`
- `top_imbalance > 0.5294`: avg next move `6.6466`, hit rate `0.968`, count `556`
- `top_imbalance < 0.3939`: avg next move `-4.8783`, hit rate `0.933`, count `941`

### INTARIAN_PEPPER_ROOT

Top correlations:
- `top_imbalance` corr `0.6507` over `9982` rows
- `micro_minus_book_mid` corr `0.3196` over `9218` rows
- `ask_gap` corr `0.2297` over `9616` rows

Top threshold edges:
- `top_imbalance < 0.4667`: avg next move `-5.4925`, hit rate `0.936`, count `534`
- `top_imbalance > 0.4667`: avg next move `5.5146`, hit rate `0.926`, count `512`
- `top_imbalance > 0.3714`: avg next move `3.9405`, hit rate `0.895`, count `883`
- `ask_gap > 3.0000`: avg next move `3.8926`, hit rate `0.888`, count `242`
- `top_imbalance < 0.3714`: avg next move `-3.8834`, hit rate `0.890`, count `909`

## Day 0

### ASH_COATED_OSMIUM

Top correlations:
- `top_imbalance` corr `0.6382` over `9985` rows
- `micro_minus_book_mid` corr `0.3155` over `9231` rows
- `ask_gap` corr `0.2657` over `9610` rows

Top threshold edges:
- `top_imbalance > 0.8400`: avg next move `7.7507`, hit rate `0.953`, count `383`
- `top_imbalance < 0.8400`: avg next move `-7.7500`, hit rate `0.949`, count `392`
- `top_imbalance > 0.5000`: avg next move `6.6682`, hit rate `0.950`, count `538`
- `top_imbalance < 0.5000`: avg next move `-6.3231`, hit rate `0.944`, count `585`
- `top_imbalance > 0.3889`: avg next move `4.6416`, hit rate `0.918`, count `950`

### INTARIAN_PEPPER_ROOT

Top correlations:
- `top_imbalance` corr `0.6521` over `9978` rows
- `micro_minus_book_mid` corr `0.3176` over `9252` rows
- `ask_gap` corr `0.2634` over `9619` rows

Top threshold edges:
- `top_imbalance < 0.4545`: avg next move `-5.7037`, hit rate `0.924`, count `540`
- `top_imbalance > 0.4545`: avg next move `5.5892`, hit rate `0.933`, count `555`
- `ask_gap > 4.0000`: avg next move `4.8774`, hit rate `0.947`, count `208`
- `top_imbalance < 0.3571`: avg next move `-4.1837`, hit rate `0.886`, count `893`
- `top_imbalance > 0.3571`: avg next move `4.0977`, hit rate `0.902`, count `916`
