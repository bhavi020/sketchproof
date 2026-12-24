from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Kind = Literal["navigation", "header", "metric", "chart", "activity", "table", "hero", "feature", "form", "panel", "footer"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{0,31}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Box(Strict):
    x: Annotated[float, Field(ge=0, le=1)]
    y: Annotated[float, Field(ge=0, le=1)]
    w: Annotated[float, Field(gt=0, le=1)]
    h: Annotated[float, Field(gt=0, le=1)]

    @model_validator(mode="after")
    def within_image(self):
        if self.x + self.w > 1.002 or self.y + self.h > 1.002:
            raise ValueError("The region must stay within the sketch.")
        return self


class Region(Strict):
    id: Identifier
    kind: Kind
    label: Name
    row: Annotated[int, Field(ge=1, le=16)]
    col: Annotated[int, Field(ge=1, le=12)]
    span: Annotated[int, Field(ge=1, le=12)]
    box: Box

    @model_validator(mode="after")
    def fits_grid(self):
        if self.col + self.span > 13:
            raise ValueError("The region exceeds the 12-column grid.")
        return self


class Blueprint(Strict):
    title: Name
    mode: Literal["dashboard", "landing", "form", "custom"]
    regions: Annotated[list[Region], Field(min_length=1, max_length=24)]

    @model_validator(mode="after")
    def unique_regions(self):
        if len({region.id for region in self.regions}) != len(self.regions):
            raise ValueError("Region IDs must be unique.")
        if sum(region.kind == "navigation" for region in self.regions) > 1:
            raise ValueError("Only one side navigation region is supported.")
        return self


class Draft(Strict):
    regions: Annotated[list[Region], Field(min_length=1, max_length=24)]
    mobile_fixed_width: bool = False

    @model_validator(mode="after")
    def unique_regions(self):
        if len({region.id for region in self.regions}) != len(self.regions):
            raise ValueError("Draft region IDs must be unique.")
        if sum(region.kind == "navigation" for region in self.regions) > 1:
            raise ValueError("Only one side navigation region is supported.")
        return self


class VerifyRequest(Strict):
    blueprint: Blueprint
    draft: Draft


class RepairRequest(VerifyRequest):
    engine: Literal["local", "vision"] = "local"

