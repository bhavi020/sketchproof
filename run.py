import argparse

import uvicorn


def main():
    parser = argparse.ArgumentParser(description="Start SketchProof Studio.")
    parser.add_argument("--port",type=int,default=8774)
    args = parser.parse_args()
    uvicorn.run("sketchproof.app:app",host="127.0.0.1",port=args.port)


if __name__ == "__main__":
    main()

