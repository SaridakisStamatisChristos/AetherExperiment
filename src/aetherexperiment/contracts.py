from typing import Literal, Annotated
from math import isfinite, fsum
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator
Scalar=bool|int|float|str
Id=Annotated[str,Field(min_length=1,max_length=128,pattern=r"^[a-zA-Z0-9_.-]+$")]

class Contract(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True,frozen=True,allow_inf_nan=False)
    @classmethod
    def from_json(cls,raw):
        from .canonical import loads,canonical
        return cls.model_validate_json(canonical(loads(raw)))

class FactorSpec(Contract):
    id:Id
    kind:Literal["float","integer","boolean","category"]
    unit:Annotated[str,Field(min_length=1,max_length=128)]="unknown"
    levels:tuple[Scalar,...]=()
    bounds:tuple[Scalar,Scalar]|None=None
    scale:Literal["linear","log"]="linear"
    role:Literal["treatment","fixed","block"]="treatment"
    probabilities:tuple[float,...]|None=None
    def valid_type(self,v):
        return type(v) is {"float":float,"integer":int,"boolean":bool,"category":str}[self.kind] and (self.kind!="float" or isfinite(v))
    @model_validator(mode="after")
    def check(self):
        if bool(self.levels)==(self.bounds is not None):
            raise ValueError("exactly one of levels or bounds required")
        if self.levels:
            if len(self.levels)>10000 or any(not self.valid_type(x) for x in self.levels) or len(set(self.levels))!=len(self.levels):
                raise ValueError("invalid or duplicate levels")
            if self.probabilities is not None and (len(self.probabilities)!=len(self.levels) or any(x<0 for x in self.probabilities) or abs(fsum(self.probabilities)-1)>1e-12):
                raise ValueError("invalid probabilities")
        else:
            lo,hi=self.bounds
            if self.kind not in ("integer","float") or not all(self.valid_type(x) for x in (lo,hi)) or lo>=hi or self.probabilities is not None:
                raise ValueError("invalid bounds")
        if self.scale=="log" and (self.kind!="float" or self.bounds is None or self.bounds[0]<=0):
            raise ValueError("log requires positive float bounds")
        if self.role=="fixed" and len(self.levels)!=1:
            raise ValueError("fixed factor requires one level")
        return self
    def admits(self,v):
        return self.valid_type(v) and (v in self.levels if self.levels else self.bounds[0]<=v<=self.bounds[1])

class MetricSpec(Contract):
    id:Id
    unit:Annotated[str,Field(min_length=1,max_length=128)]
    definition:Annotated[str,Field(min_length=1,max_length=512)]
    direction:Literal["min","max","none"]="none"
    required:bool=True
    minimum:float|None=None
    maximum:float|None=None
    atol:Annotated[float,Field(ge=0)]=0.0
    rtol:Annotated[float,Field(ge=0)]=0.0
    @model_validator(mode="after")
    def range_check(self):
        if self.minimum is not None and self.maximum is not None and self.minimum>self.maximum:
            raise ValueError("metric range reversed")
        return self

class Budget(Contract):
    max_trials:Annotated[int,Field(ge=1,le=10000)]=10000
    max_workers:Annotated[int,Field(ge=1,le=16)]=16
    max_attempts:Annotated[int,Field(ge=1,le=10)]=3
    timeout_s:Annotated[float,Field(gt=0,le=86400)]=120.0
    campaign_s:Annotated[float,Field(gt=0,le=86400)]=600.0
    result_bytes:Annotated[int,Field(ge=1,le=10*1024*1024)]=10*1024*1024
    artifact_bytes:Annotated[int,Field(ge=1,le=1024**3)]=1024**3

class Expression(Contract):
    op: Literal["factor","constant","add","sub","mul"]
    factor: Id|None=None
    value: Scalar|None=None
    args: tuple["Expression",...]=()
    @model_validator(mode="after")
    def check(self):
        if self.op=="factor" and self.factor is not None and self.value is None and not self.args:
            return self
        if self.op=="constant" and self.factor is None and self.value is not None and not self.args:
            return self
        if self.op in ("add","sub","mul") and self.factor is None and self.value is None and len(self.args)==2:
            return self
        raise ValueError("invalid expression shape")

class Predicate(Contract):
    left: Expression
    op: Literal["eq","ne","lt","le","gt","ge"]
    right: Expression

class DesignSpec(Contract):
    method:Literal["grid","oat","factorial","block","iid","lhs","sobol"]
    size:Annotated[int,Field(ge=1,le=10000)]=1
    replicates:Annotated[int,Field(ge=1,le=100)]=1
    randomize:bool=False
    paired:bool=False
    baseline:tuple[Scalar,...]=()
    constraints:Annotated[tuple[Predicate,...],Field(max_length=32)]=()

class InputArtifact(Contract):
    id:Id
    sha256:Annotated[str,Field(pattern=r"^[0-9a-f]{64}$")]
    bytes:Annotated[int,Field(ge=1,le=10*1024*1024)]
    media_type:Literal["application/json"]="application/json"
    unit:Annotated[str,Field(min_length=1,max_length=128)]

class ResearchPlan(Contract):
    schema_version:Literal[1]=1
    question:Annotated[str,Field(min_length=1,max_length=4096)]
    evaluator:Id
    evaluator_version:Id
    factors:Annotated[tuple[FactorSpec,...],Field(min_length=1,max_length=16)]
    metrics:Annotated[tuple[MetricSpec,...],Field(min_length=1,max_length=32)]
    design:DesignSpec
    entropy:Annotated[int,Field(ge=0,lt=2**256)]
    experimental_unit:Annotated[str,Field(min_length=1,max_length=256)]
    primary_metric:Id
    inputs:Annotated[tuple[InputArtifact,...],Field(max_length=8)]=()
    alpha:Annotated[float,Field(gt=0,lt=1)]=0.05
    failure_policy:Literal["withhold","exploratory_complete_case"]="withhold"
    analysis_family:Literal["descriptive","iid_mean","qmc_mean","paired","welch","factorial","sensitivity"]="descriptive"
    minimum_units:Annotated[int,Field(ge=2,le=10000)]=2
    contrast_points:tuple[tuple[int,int],...]=()
    contrast_family_size:Annotated[int,Field(ge=1,le=1000)]=1
    hypothesis:str|None=None
    budget:Budget=Budget()
    @model_validator(mode="after")
    def check(self):
        for items in (self.factors,self.metrics,self.inputs):
            if len({x.id for x in items})!=len(items):
                raise ValueError("duplicate identifier")
        if self.primary_metric not in {x.id for x in self.metrics}:
            raise ValueError("unknown primary metric")
        if self.design.baseline and (len(self.design.baseline)!=len(self.factors) or not all(f.admits(x) for f,x in zip(self.factors,self.design.baseline))):
            raise ValueError("invalid baseline")
        if self.analysis_family=="qmc_mean" and self.design.method not in ("lhs","sobol"):
            raise ValueError("QMC analysis requires randomized QMC design")
        if self.analysis_family=="iid_mean" and self.design.method not in ("iid","grid","oat"):
            raise ValueError("IID analysis incompatible with design")
        if self.contrast_points and (len(self.contrast_points)>self.contrast_family_size or len(set(self.contrast_points))!=len(self.contrast_points) or any(a<0 or b<0 or a==b for a,b in self.contrast_points)):
            raise ValueError("invalid predeclared contrast points")
        if self.analysis_family=="paired" and not self.design.paired:
            raise ValueError("paired analysis requires declared pair design")
        if self.analysis_family=="factorial" and self.design.method not in ("factorial","block"):
            raise ValueError("factorial analysis requires coded design")
        if self.design.constraints and self.design.method not in ("grid","oat"):
            raise ValueError("constraints only admitted for grid/OAT")
        if self.design.method=="oat" and not self.design.baseline:
            raise ValueError("OAT needs baseline")
        if self.design.paired and self.design.method not in {"grid","oat","factorial","block"}:
            raise ValueError("pairing not admitted")
        return self

class TrialSpec(Contract):
    id:str
    point:Annotated[int,Field(ge=0)]
    replicate:Annotated[int,Field(ge=0)]
    parameters:tuple[Scalar,...]
    stream:str
    pair:str|None=None
    point_id:str
    block:str|None=None
    codes:tuple[int,...]=()
    ordinal:Annotated[int,Field(ge=0)]
    coordinates:tuple[float,...]=()
    input_hashes:tuple[str,...]=()
