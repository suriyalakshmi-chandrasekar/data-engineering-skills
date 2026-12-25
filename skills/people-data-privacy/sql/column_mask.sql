-- Unity Catalog: mask at the table, so every tool that queries it gets the same rule.
-- Replace demo.* and the group name with your own.
CREATE OR REPLACE FUNCTION demo.security.mask_amount(amount DECIMAL(18, 2))
RETURN CASE WHEN is_account_group_member('people_data_restricted') THEN amount END;

ALTER TABLE demo.silver.employment ALTER COLUMN annual_salary SET MASK demo.security.mask_amount;
