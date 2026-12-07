create or replace procedure updateIngredient(
    pID in number,
    pname              in varchar2,
    pglutenfree        in number,
    pvegan             in number,
    pcarbohydratesgram in number,
    plipidsgram        in number,
    pproteinsgram      in number,
    pmeasurementunit   in varchar2
) as
begin

    update Ingredient
    set         name               =    pname,              
                glutenfree         =    pglutenFree         ,     
                vegan              =    pvegan              ,          
                carbohydratesgram  =    pcarbohydratesGram  ,
                lipidsgram         =    plipidsGram         ,
                proteinsgram       =    pproteinsGram       ,
                measurementunit    =    pmeasurementUnit  
    where id = pID;
end;
/