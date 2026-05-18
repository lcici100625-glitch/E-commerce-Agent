```mermaid
graph TD
    A[开始] --> B[FlowerFilter]
    B -->|条件过滤| C{FlowerFilter结果?}
    C -->|有数据| D[FlowerFallback]
    C -->|无数据| E[执行Fallback查询]
    E --> D
    
    D --> F[ColorFilter]
    F -->|颜色过滤| G{ColorFilter结果?}
    G -->|有数据| H[ColorFallback]
    G -->|无数据| I[执行Fallback查询]
    I --> H
    
    H --> J[PriceFilter]
    J -->|价格区间过滤| K{PriceFilter结果?}
    K -->|有数据| L[PriceFallback]
    K -->|无数据| M[执行Fallback查询]
    M --> L
    
    L --> N[RecipientsFilter]
    N -->|收礼人过滤| O{RecipientsFilter结果?}
    O -->|有数据| P[RecipientsFallback]
    O -->|无数据| Q[执行Fallback查询]
    Q --> P
    
    P --> R[OccasionFilter]
    R -->|场景过滤| S{OccasionFilter结果?}
    S -->|有数据| T[OccasionFallback]
    S -->|无数据| U[执行Fallback查询]
    U --> T
    
    T --> V[最终查询]
    V -->|计算匹配度| W[排序字段]
    W -->|flower_match DESC| X[颜色匹配]
    X -->|color_match DESC| Y[价格匹配]
    Y -->|price_match DESC| Z[收礼人匹配]
    Z -->|recipients_match DESC| AA[场景匹配]
    AA -->|occasion_match DESC| AB[综合评分]
    AB -->|ID DESC| AC[取前6条]
    AC --> AD[结束]
    
    style A fill:#90EE90,stroke:#006400
    style AD fill:#FFB6C1,stroke:#8B0000
    style B,F,J,N,R fill:#87CEFA,stroke:#00008B
    style D,H,L,P,T fill:#FFD700,stroke:#FF8C00
    style V fill:#DDA0DD,stroke:#800080
```