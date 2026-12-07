create or replace procedure deleteIngredient(
    pID in number

) as
begin

    delete from Ingredient
    where id = pID;
end;
/