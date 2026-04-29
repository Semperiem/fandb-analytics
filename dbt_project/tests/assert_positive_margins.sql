-- Test: all menu items must have a positive contribution margin
-- Fails if any item has cost >= price (would mean we lose money on every sale)

select
    item_id,
    item_name,
    price_vnd,
    cost_vnd,
    price_vnd - cost_vnd as contribution_margin_vnd
from {{ ref('stg_menu_items') }}
where price_vnd - cost_vnd <= 0
