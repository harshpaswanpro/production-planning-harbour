-- name: checks
select count(distinct day) as days, min(day) as first_day, max(day) as last_day, count(distinct product) as products,
       count(*) filter (where tonnes is null) as blanks, count(*) filter (where tonnes < 0) as negatives,
       date_diff('day', min(day), max(day)) + 1 - count(distinct day) as missing_days
from moves;

-- name: totals
select product, sum(tonnes) filter (where kind = 'orders') as orders, sum(tonnes) filter (where kind = 'made') as made,
       sum(tonnes) filter (where kind = 'issued') as issued, sum(tonnes) filter (where kind = 'delivered') as delivered
from moves group by product order by orders desc, product;

-- name: weekly
select product, date_diff('day', (select min(day) from moves), day) // 7 as week,
       sum(tonnes) filter (where kind = 'orders') as orders, sum(tonnes) filter (where kind = 'made') as made
from moves
group by product, week
having count(distinct day) = 7
order by product, week;

-- name: weekdays
select dayname(day) as weekday, sum(tonnes) filter (where kind = 'orders') as orders, sum(tonnes) filter (where kind = 'made') as made
from moves group by weekday, isodow(day) order by isodow(day) % 7;

-- name: daily
select product, day, sum(tonnes) filter (where kind = 'orders') as orders, sum(tonnes) filter (where kind = 'delivered') as delivered
from moves group by product, day order by product, day;

-- name: plants
select product, list(distinct plant order by plant) as plants
from links where plant is not null group by product order by product;
