create or replace procedure addmealingredient (
   pmealID          in number,
   pingredientID    in number,
   pamount          in number
) as
begin
   insert into recipe (
      mealID,
      ingredientID,
      amount
   ) values
      ( pmealID,
        pingredientID,
        pamount );

end;
/