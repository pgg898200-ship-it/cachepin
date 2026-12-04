// Run from a Tapes checkout to decode one captured Chat Completions response.
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"os"

	"github.com/papercomputeco/tapes/pkg/sse"
)

func decode(source io.Reader, target io.Writer) error {
	events := sse.NewTeeReader(source, io.Discard)
	chunks := json.NewEncoder(target)
	for {
		event, err := events.Next()
		if err != nil {
			return err
		}
		if event == nil {
			return fmt.Errorf("capture ended before [DONE]")
		}
		switch event.Data {
		case "":
			continue
		case "[DONE]":
			return nil
		}
		if err := chunks.Encode(json.RawMessage(event.Data)); err != nil {
			return err
		}
	}
}

func main() {
	if err := decode(os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
