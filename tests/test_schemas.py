from app.state.schemas import AnalysisResult, PaperRecord, TaskState, TaskStatus


def test_paper_record_minimal():
    p = PaperRecord(title="Test Paper")
    assert p.title == "Test Paper"
    assert p.authors == []


def test_task_state_roundtrip():
    t = TaskState(task_id="t1", query="quantum", status=TaskStatus.RUNNING)
    data = t.model_dump(mode="json")
    t2 = TaskState.model_validate(data)
    assert t2.task_id == "t1"
    assert t2.status == TaskStatus.RUNNING


def test_analysis_result():
    a = AnalysisResult(summary="ok", keywords=["a", "b"])
    assert a.keywords == ["a", "b"]
