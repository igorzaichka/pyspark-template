# Publish through Delta Sharing

Sharing is an operator action after a product has published and reviewed its tables.
The pipeline never provisions recipients or grants access. Unity Catalog administrators
select the intended metastore, region, share owner, recipient, and data products.
The example below uses Databricks-to-Databricks sharing; obtain the recipient's sharing
identifier directly from its administrator.

```sql
CREATE SHARE IF NOT EXISTS customer_product_share;
ALTER SHARE customer_product_share
ADD TABLE gold.customer_product.active_customers_by_country;

CREATE RECIPIENT partner_org USING ID '<recipient-sharing-identifier>';
GRANT SELECT ON SHARE customer_product_share TO RECIPIENT partner_org;
```

Replace the recipient identifier and review existing share contents before executing;
`ADD TABLE` is a deliberate registration step, rather than a repeatable pipeline task.
Share reviewed gold outputs or approved bronze/silver objects according to their owners'
contracts. Cross-region and marketplace distribution require additional provisioning,
compatibility checks, access review, and possible egress charges.

See the [official sharing overview](https://docs.databricks.com/aws/en/delta-sharing/)
for supported recipient protocols and setup. Sharing SQL is kept in this operator guide
because the pinned SQLFluff Databricks dialect cannot parse `CREATE SHARE`.
