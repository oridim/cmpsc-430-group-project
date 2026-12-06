create or replace procedure insertingredients (
    --What even is this oracle syntax. I miss @. I miss using the same types.
   pname              in varchar2,
   pglutenfree        in number,
   pvegan             in number,
   pcarbohydratesgram in number,
   plipidsgram        in number,
   pproteinsgram      in number,
   pmeasurementunit   in varchar2
) as
begin
   insert into ingredient (
      name,
      glutenfree,
      vegan,
      carbohydratesgram,
      lipidsgram,
      proteinsgram,
      measurementunit
   ) values
      ( pname,
        pglutenfree,
        pvegan,
        pcarbohydratesgram,
        plipidsgram,
        pproteinsgram,
        pmeasurementunit );
end;
/